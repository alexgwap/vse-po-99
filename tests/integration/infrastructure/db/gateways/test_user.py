import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import select, text

from tests.support.concurrency import wait_for_postgres_lock
from tests.support.orders import CheckoutFactory
from vse_po_99.application.dto.address import SaveAddressDto
from vse_po_99.application.dto.user import UserCreateDto, UserUpdateDto
from vse_po_99.domain.errors import RuleError
from vse_po_99.infrastructure.db.gateways.account import AccountDBGateway
from vse_po_99.infrastructure.db.gateways.address import AddressDBGateway
from vse_po_99.infrastructure.db.gateways.user import UserDBGateway
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.cart import CartItem
from vse_po_99.infrastructure.db.models.order import Order
from vse_po_99.infrastructure.db.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.postgres, pytest.mark.asyncio]


async def test_delete_scrubs_account_and_retains_order_history(pg_shop):
    customer = pg_shop.customer
    checkout = CheckoutFactory.build()
    order = await pg_shop.checkout_cart(pg_shop.pickup, 1, checkout)
    events = await pg_shop.events(order.id)

    address = SaveAddressDto(city="Tyumen", street="Test", house="7", preferred=True)
    async with pg_shop.sessions() as db:
        row = await db.get(User, customer.id)
        assert row is not None
        row.phone = "+79001234567"
        row.preferences = {"workspace": "test"}
        row.retained_session_id = "previous-session"
        await AddressDBGateway(db).save(customer.id, address)
        cart = pg_shop.cart(db)
        await cart.merge(customer.id, None)
        await cart.set_item(customer.id, pg_shop.pickup, 2, False)
        await cart.set_item(customer.id, pg_shop.pickup, 1, True)
        await db.commit()

        gateway = UserDBGateway(db)
        await gateway.delete(customer.id)
        await db.commit()
        await gateway.delete(customer.id)
        await db.commit()

    async with pg_shop.sessions() as db:
        row = await db.get(User, customer.id)
        assert row is not None
        assert row.deleted_at is not None
        assert row.email != customer.email
        assert (row.first_name, row.last_name, row.phone, row.preferences) == (
            "",
            "",
            None,
            None,
        )
        assert (row.password_hash, row.retained_session_id, row.access_version) == (
            "",
            None,
            1,
        )
        assert row.blocked
        assert not row.is_verified
        assert await AddressDBGateway(db).addresses(customer.id) == []
        assert (
            await db.scalar(select(CartItem).where(CartItem.owner == customer.id))
            is None
        )
        saved = await db.get(Order, order.id)
        assert saved is not None
        assert (saved.customer, saved.name) == (customer.id, checkout.name)
        assert await pg_shop.events(order.id) == events
        (audit,) = (await db.scalars(select(AuditEntry))).all()
        assert (audit.author, audit.target, audit.change) == (
            customer.id,
            f"user/{customer.id}",
            {"deleted": True},
        )

        accounts = AccountDBGateway(db)
        with pytest.raises(RuleError, match=r"^inactive_session$"):
            await accounts.active_user(customer.id)
        with pytest.raises(RuleError, match=r"^not_found$"):
            await accounts.change(
                pg_shop.admin.id, customer.id, customer.role, False, "Restore access"
            )
        assert customer.id not in {
            account.id for account in await accounts.directory(0)
        }
        gateway = UserDBGateway(db)
        assert await gateway.read_by_id(customer.id) is None
        assert await gateway.lock_user(customer.id) is None
        assert (
            await gateway.update(customer.id, UserUpdateDto(first_name="New")) is None
        )
        assert await gateway.read_by_email(customer.email) is None
        replacement = await gateway.create(
            str(uuid4()),
            UserCreateDto(
                email=customer.email,
                first_name="New",
                last_name="Customer",
                password_hash=uuid4().hex,
            ),
        )
        assert replacement is not None
        assert replacement.id != customer.id
        await db.commit()


async def test_last_active_admin_cannot_delete_account(pg_shop):
    async with pg_shop.sessions() as db:
        with pytest.raises(RuleError, match=r"^last_admin$"):
            await UserDBGateway(db).delete(pg_shop.admin.id)
        await db.rollback()
        assert (
            await AccountDBGateway(db).active_user(pg_shop.admin.id)
        ).is_active_admin
        assert (await db.scalars(select(AuditEntry))).all() == []


@pytest.mark.parametrize("resource", ["address", "cart"])
async def test_waiting_writes_cannot_restore_removed_account_data(pg_shop, resource):
    user_id = pg_shop.customer.id
    waiting_pid = asyncio.get_running_loop().create_future()
    async with pg_shop.sessions() as first, pg_shop.sessions() as observer:
        holder = await first.scalar(text("SELECT pg_backend_pid()"))
        await UserDBGateway(first).delete(user_id)

        async def write_as_customer():
            async with pg_shop.sessions() as second:
                waiting_pid.set_result(
                    await second.scalar(text("SELECT pg_backend_pid()"))
                )
                write = (
                    AddressDBGateway(second).save(
                        user_id, SaveAddressDto(city="Tyumen", street="Test", house="7")
                    )
                    if resource == "address"
                    else pg_shop.cart(second).merge(user_id, None)
                )
                with pytest.raises(RuleError, match=r"^inactive_session$"):
                    await write

        async with asyncio.timeout(5), asyncio.TaskGroup() as group:
            group.create_task(write_as_customer())
            await wait_for_postgres_lock(
                observer, holder=holder, contender=await waiting_pid
            )
            await first.commit()
