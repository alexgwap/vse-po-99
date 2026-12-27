from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleCode, require
from vse_po_99.infrastructure.db.models.user import User

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


async def lock_admin_access(session: AsyncSession) -> None:
    await session.execute(select(func.pg_advisory_xact_lock(99001)))


async def has_other_active_admin(session: AsyncSession, user_id: str) -> bool:
    return (
        await session.scalar(
            select(User.id)
            .where(
                User.id != user_id,
                User.deleted_at.is_(None),
                User.role == Role.ADMIN,
                User.is_verified,
                ~User.blocked,
            )
            .limit(1)
        )
        is not None
    )


async def lock_existing_account(session: AsyncSession, user_id: str) -> None:
    # Cart and address writes must finish before account data can be removed.
    found = await session.scalar(
        select(User.id)
        .where(User.id == user_id, User.deleted_at.is_(None))
        .with_for_update(read=True)
    )
    require(found is not None, RuleCode.INACTIVE_SESSION)
