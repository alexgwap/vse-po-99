import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import select, text

from tests.support.concurrency import wait_for_postgres_lock
from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleError
from vse_po_99.infrastructure.db.gateways.account import AccountDBGateway
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.postgres, pytest.mark.asyncio]


@pytest.mark.parametrize(
    ("new_role", "blocked", "error"),
    [
        (Role.CUSTOMER, False, "admin_required"),
        (Role.ADMIN, True, "inactive_session"),
    ],
)
async def test_waiting_admin_rechecks_access_before_mutation(
    pg_shop, new_role, blocked, error
):
    peer = str(uuid4())
    contender_pid = asyncio.get_running_loop().create_future()
    async with pg_shop.sessions() as first, pg_shop.sessions() as observer:
        first.add(
            User(
                id=peer,
                email=f"{peer}@example.org",
                first_name="Other",
                last_name="Admin",
                password_hash=uuid4().hex,
                role=Role.ADMIN,
                is_verified=True,
            )
        )
        await first.commit()
        holder = await first.scalar(text("SELECT pg_backend_pid()"))
        await AccountDBGateway(first).change(
            pg_shop.admin.id, peer, new_role, blocked, "Retire access"
        )

        async def change_as_peer():
            async with pg_shop.sessions() as second:
                gateway = AccountDBGateway(second)
                assert (await gateway.active_user(peer)).role == Role.ADMIN
                cached = await second.get(User, peer)
                assert cached is not None
                contender_pid.set_result(
                    await second.scalar(text("SELECT pg_backend_pid()"))
                )
                with pytest.raises(RuleError, match=f"^{error}$"):
                    await gateway.change(
                        peer, pg_shop.admin.id, Role.CUSTOMER, False, "Change role"
                    )

        async with asyncio.timeout(5), asyncio.TaskGroup() as group:
            group.create_task(change_as_peer())
            await wait_for_postgres_lock(
                observer, holder=holder, contender=await contender_pid
            )
            await first.commit()

        former = await observer.get(User, peer)
        admin = await observer.get(User, pg_shop.admin.id)
        assert former is not None
        assert admin is not None
        assert (former.role, former.blocked, former.access_version) == (
            new_role,
            blocked,
            1,
        )
        assert (admin.role, admin.blocked, admin.access_version) == (
            Role.ADMIN,
            False,
            0,
        )
        audit = (await observer.scalars(select(AuditEntry))).all()
        assert [(row.author, row.target, row.reason) for row in audit] == [
            (admin.id, f"user/{peer}", "Retire access")
        ]
