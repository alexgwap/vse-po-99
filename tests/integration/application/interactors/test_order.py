import asyncio
from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text

from tests.support.concurrency import wait_for_postgres_lock
from tests.support.orders import CheckoutFactory, VersionFactory, delivery_address
from vse_po_99.application.dto.cart import CartItemDto
from vse_po_99.application.dto.order import EditOrderDto, PhoneOrderDto
from vse_po_99.application.interactors.order import (
    ClaimOrderInteractor,
    DispatchOrderInteractor,
    EditOrderInteractor,
    MarkOrderReadyInteractor,
    StartCookingInteractor,
)
from vse_po_99.domain.errors import RuleError
from vse_po_99.domain.order import FulfillmentMethod
from vse_po_99.domain.restaurant import PaymentMethod
from vse_po_99.infrastructure.db.models.cart import CartItem
from vse_po_99.infrastructure.db.models.order import Order

pytestmark = [pytest.mark.integration, pytest.mark.postgres, pytest.mark.asyncio]


async def test_checkout_retry_preserves_new_basket_and_rejects_changed_body(pg_shop):
    body = CheckoutFactory.build()
    key = uuid4().hex
    async with pg_shop.sessions() as db:
        owner = await pg_shop.cart(db).merge(pg_shop.customer.id, None)
        await pg_shop.cart(db).set_item(owner, pg_shop.pickup, 1, False)
        await db.commit()
        first = await pg_shop.checkout(db)(body, key, pg_shop.customer)

    async with pg_shop.sessions() as db:
        await pg_shop.cart(db).merge(owner, None)
        await pg_shop.cart(db).set_item(owner, pg_shop.bundle, 3, False)
        await db.commit()
        retry = await pg_shop.checkout(db)(body, key, pg_shop.customer)
        assert retry.id == first.id
        assert retry.total == Decimal("99.50")
        with pytest.raises(RuleError, match=r"^idempotency_conflict$"):
            await pg_shop.checkout(db)(
                replace(body, name="Different"), key, pg_shop.customer
            )

    async with pg_shop.sessions() as observer:
        assert await observer.scalar(select(func.count()).select_from(Order)) == 1
        remaining = await observer.execute(select(CartItem.product, CartItem.quantity))
        assert remaining.tuples().all() == [(pg_shop.bundle, 3)]
    assert await pg_shop.events(first.id) == ([(1, "created")], [(1, "created")])


@pytest.mark.parametrize("reuse_key", [True, False], ids=["same-key", "two-keys"])
async def test_concurrent_checkout_consumes_one_basket(pg_shop, reuse_key):
    body = CheckoutFactory.build()
    key = uuid4().hex
    user = pg_shop.customer
    started = asyncio.get_running_loop().create_future()

    async with pg_shop.sessions() as first, pg_shop.sessions() as observer:
        await pg_shop.cart(first).merge(user.id, None)
        await pg_shop.cart(first).set_item(user.id, pg_shop.pickup, 1, False)
        await first.commit()
        if reuse_key:
            assert (
                await pg_shop.gateway(first).prior(f"{user.id}:False:{key}", "") is None
            )
        else:
            await pg_shop.cart(first).merge(user.id, None)
        holder = await first.scalar(text("SELECT pg_backend_pid()"))

        async def replay():
            async with pg_shop.sessions() as second:
                started.set_result(await second.scalar(text("SELECT pg_backend_pid()")))
                if reuse_key:
                    return await pg_shop.checkout(second)(body, key, user)
                with pytest.raises(RuleError, match=r"^invalid_items$"):
                    await pg_shop.checkout(second)(body, uuid4().hex, user)
                return None

        async with asyncio.timeout(5):
            async with asyncio.TaskGroup() as group:
                contender = group.create_task(replay())
                await wait_for_postgres_lock(
                    observer, holder=holder, contender=await started
                )
                result = await pg_shop.checkout(first)(body, key, user)

        if reuse_key:
            assert contender.result().id == result.id
            assert contender.result().number == result.number
        else:
            assert contender.result() is None
        assert await observer.scalar(select(func.count()).select_from(Order)) == 1
        assert await observer.scalar(select(func.count()).select_from(CartItem)) == 0
    assert await pg_shop.events(result.id) == ([(1, "created")], [(1, "created")])


@pytest.mark.parametrize(
    "operation", ["claim", "dispatch", "edit-before-cook", "cook-before-edit"]
)
async def test_two_commands_with_same_version_serialize(pg_shop, operation):
    pickup = operation != "dispatch"
    if pickup:
        first = await pg_shop.checkout_cart(pg_shop.pickup, 1)
    else:
        first = await pg_shop.checkout_cart(
            pg_shop.bundle,
            2,
            CheckoutFactory.build(
                method=FulfillmentMethod.DELIVERY, address=delivery_address()
            ),
        )

    version = first.version
    basic = VersionFactory.build(id=first.id, version=version)
    if operation != "claim":
        async with pg_shop.sessions() as db:
            claimed = await pg_shop.command(db, ClaimOrderInteractor)(
                basic, pg_shop.chef
            )
        confirmed = await pg_shop.confirm(
            first.id, claimed.version, tariff=None if pickup else "8"
        )
        version = confirmed.version
        if not pickup:
            async with pg_shop.sessions() as db:
                cooking = await pg_shop.command(db, StartCookingInteractor)(
                    VersionFactory.build(id=first.id, version=version),
                    pg_shop.chef,
                )
                ready = await pg_shop.command(db, MarkOrderReadyInteractor)(
                    VersionFactory.build(id=first.id, version=cooking.version),
                    pg_shop.chef,
                )
                version = ready.version
        basic = VersionFactory.build(id=first.id, version=version)

    if operation == "claim":
        first_command, first_dto, second_command, second_dto = (
            ClaimOrderInteractor,
            basic,
            ClaimOrderInteractor,
            basic,
        )
        winner = "claim"
    elif operation == "dispatch":
        first_command, first_dto, second_command, second_dto = (
            DispatchOrderInteractor,
            basic,
            DispatchOrderInteractor,
            basic,
        )
        winner = "dispatch"
    else:
        edit = EditOrderDto(
            id=first.id,
            version=version,
            agreed=True,
            tariff=None,
            custom_fee=None,
            reason="Актуализация количества",
            order=PhoneOrderDto(
                name="Test customer",
                phone="+70000000000",
                method=FulfillmentMethod.PICKUP,
                address=None,
                address_id=None,
                kitchen_note=None,
                courier_note=None,
                payment=PaymentMethod.TERMINAL,
                cash=None,
                exact=False,
                consent=True,
                desired=None,
                items=(CartItemDto(id=pg_shop.pickup, quantity=2),),
            ),
        )
        if operation == "edit-before-cook":
            first_command, first_dto, second_command, second_dto = (
                EditOrderInteractor,
                edit,
                StartCookingInteractor,
                basic,
            )
            winner = "edit"
        else:
            first_command, first_dto, second_command, second_dto = (
                StartCookingInteractor,
                basic,
                EditOrderInteractor,
                edit,
            )
            winner = "cook"

    previous_history, _ = await pg_shop.events(first.id)
    pid_ready = asyncio.get_running_loop().create_future()
    async with pg_shop.sessions() as owner, pg_shop.sessions() as observer:
        await pg_shop.gateway(owner).fetch(first.id, version)
        owner_pid = await owner.scalar(text("SELECT pg_backend_pid()"))

        async def competing_command():
            async with pg_shop.sessions() as db:
                pid_ready.set_result(await db.scalar(text("SELECT pg_backend_pid()")))
                with pytest.raises(RuleError, match=r"^stale_version$"):
                    await pg_shop.command(db, second_command)(
                        second_dto, pg_shop.courier
                    )

        async with asyncio.timeout(5):
            async with asyncio.TaskGroup() as group:
                group.create_task(competing_command())
                contender_pid = await pid_ready
                await wait_for_postgres_lock(
                    observer, holder=owner_pid, contender=contender_pid
                )
                updated = await pg_shop.command(owner, first_command)(
                    first_dto, pg_shop.chef
                )

    assert updated.version == version + 1
    history, outbox = await pg_shop.events(first.id)
    assert history == outbox
    assert history == [*previous_history, (version + 1, winner)]
    assert [event_version for event_version, _ in history] == list(
        range(1, version + 2)
    )
    async with pg_shop.sessions() as observer:
        order = await observer.get(Order, first.id)
        assert order.version == version + 1
        if winner == "claim":
            assert order.operator == pg_shop.chef.id
        elif winner == "dispatch":
            assert order.courier == pg_shop.chef.id
        elif winner == "edit":
            assert order.subtotal == Decimal("199.00")
        else:
            assert order.subtotal == Decimal("99.50")


@pytest.mark.parametrize("operation", ["checkout", "claim"])
async def test_response_lost_after_commit_is_recoverable_without_duplicate_event(
    pg_shop, operation
):
    from uuid import uuid7

    from tests.support.orders import LocalMenuURLs, OutboxReadback
    from vse_po_99.application.interactors.order import CreateOrderInteractor
    from vse_po_99.infrastructure.db.gateways.address import AddressDBGateway
    from vse_po_99.infrastructure.db.gateways.restaurant import RestaurantDBGateway

    committed = []

    class LostResponse(OutboxReadback):
        async def after_commit(self, oid: str) -> None:
            await super().after_commit(oid)
            committed.append(oid)
            # The caller is gone before it can read the command response.
            raise asyncio.CancelledError

    body = CheckoutFactory.build()
    key = uuid4().hex
    user = pg_shop.customer
    if operation == "checkout":
        async with pg_shop.sessions() as db:
            owner = await pg_shop.cart(db).merge(user.id, None)
            await pg_shop.cart(db).set_item(owner, pg_shop.pickup, 1, False)
            await db.commit()
            checkout = CreateOrderInteractor(
                pg_shop.gateway(db),
                RestaurantDBGateway(db, LocalMenuURLs()),
                pg_shop.cart(db),
                AddressDBGateway(db),
                db,
                LostResponse(pg_shop.sessions),
                uuid7,
            )
            with pytest.raises(asyncio.CancelledError):
                await checkout(body, key, user)
        (oid,) = committed
        async with pg_shop.sessions() as db:
            saved = await pg_shop.checkout(db)(body, key, user)
            assert saved.id == oid
            assert saved.total == Decimal("99.50")
            assert await db.scalar(select(func.count()).select_from(CartItem)) == 0
            assert await db.scalar(select(func.count()).select_from(Order)) == 1
        expected = [(1, "created")]
    else:
        original = await pg_shop.checkout_cart(pg_shop.pickup, 1)
        args = VersionFactory.build(id=original.id, version=original.version)
        async with pg_shop.sessions() as db:
            claim = ClaimOrderInteractor(
                pg_shop.gateway(db), db, LostResponse(pg_shop.sessions)
            )
            with pytest.raises(asyncio.CancelledError):
                await claim(args, pg_shop.chef)
        (oid,) = committed
        assert oid == original.id
        async with pg_shop.sessions() as db:
            saved = await pg_shop.gateway(db).view(oid, pg_shop.chef, staff=True)
            assert saved.version == original.version + 1
            assert saved.operator == pg_shop.chef.id
            with pytest.raises(RuleError, match=r"^stale_version$"):
                await pg_shop.command(db, ClaimOrderInteractor)(args, pg_shop.chef)
        expected = [(1, "created"), (2, "claim")]

    assert await pg_shop.events(oid) == (expected, expected)


@pytest.mark.redis
async def test_revocation_denies_new_request_while_authenticated_claim_finishes(
    pg_shop, redis_client
):
    from vse_po_99.application.interactors.auth import AuthenticateInteractor
    from vse_po_99.config.auth import AuthConfig
    from vse_po_99.config.session import SessionConfig
    from vse_po_99.domain.access import Role
    from vse_po_99.infrastructure.auth.session.signer import ItsDangerousSessionSigner
    from vse_po_99.infrastructure.auth.session.store import RedisSessionStore
    from vse_po_99.infrastructure.db.gateways.account import AccountDBGateway

    saved = await pg_shop.checkout_cart(pg_shop.pickup, 1)
    args = VersionFactory.build(id=saved.id, version=saved.version)
    config = SessionConfig()
    store = RedisSessionStore(redis_client, config, AuthConfig())
    signer = ItsDangerousSessionSigner(config)
    chef = pg_shop.chef
    raw_session = await store.create(chef.id, chef.email, "race")
    cookie = signer.sign(raw_session)
    contender_pid = asyncio.get_running_loop().create_future()

    async with pg_shop.sessions() as holder, pg_shop.sessions() as observer:
        await pg_shop.gateway(holder).fetch(saved.id, saved.version)
        holder_pid = await holder.scalar(text("SELECT pg_backend_pid()"))

        async def claim():
            async with pg_shop.sessions() as db:
                identity = await AuthenticateInteractor(
                    signer, store, AccountDBGateway(db)
                ).identify(cookie)
                assert identity is not None
                contender_pid.set_result(
                    await db.scalar(text("SELECT pg_backend_pid()"))
                )
                return await pg_shop.command(db, ClaimOrderInteractor)(
                    args, identity[1]
                )

        async with asyncio.timeout(5), asyncio.TaskGroup() as group:
            task = group.create_task(claim())
            await wait_for_postgres_lock(
                observer, holder=holder_pid, contender=await contender_pid
            )
            async with pg_shop.sessions() as admin:
                await AccountDBGateway(admin).change(
                    pg_shop.admin.id, chef.id, Role.CHEF, True, "End shift access"
                )
                await admin.commit()
            fresh_request = AuthenticateInteractor(
                signer, store, AccountDBGateway(observer)
            )
            assert await fresh_request.identify(cookie) is None
            assert await store.get(raw_session) is not None
            assert not task.done()
            await holder.commit()
    assert task.result().operator == chef.id
    expected = [(1, "created"), (2, "claim")]
    assert await pg_shop.events(saved.id) == (expected, expected)
