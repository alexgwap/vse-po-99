from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.account import (
    AccountDto,
    PreferencesDto,
)
from vse_po_99.application.errors import found
from vse_po_99.application.interfaces import AccountGateway
from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleCode, RuleError, require
from vse_po_99.infrastructure.db.gateways.user_locks import (
    has_other_active_admin,
    lock_admin_access,
)
from vse_po_99.infrastructure.db.mappers.user import UserDBMapper
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.user import User as UserRow

if TYPE_CHECKING:
    from sqlalchemy.engine import Row

    from vse_po_99.application.dto.account import (
        AccountProfileUpdateDto,
    )
    from vse_po_99.domain.user import User


class AccountDBGateway(AccountGateway):
    _mapper = UserDBMapper()

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def active_user(self, user_id: str) -> User:
        row = await self._session.get(UserRow, user_id, populate_existing=True)
        if row is None:
            raise RuleError(RuleCode.INACTIVE_SESSION)
        user = self._mapper.to_domain(row)
        require(user.is_active, RuleCode.INACTIVE_SESSION)
        return user

    async def directory(self, offset: int) -> list[AccountDto]:
        rows = await self._session.execute(
            select(
                UserRow.id,
                UserRow.first_name,
                UserRow.last_name,
                UserRow.email,
                UserRow.phone,
                UserRow.role,
                UserRow.blocked,
                UserRow.is_verified,
            )
            .where(UserRow.deleted_at.is_(None))
            .order_by(UserRow.id)
            .limit(50)
            .offset(offset)
        )
        return [self._account(row) for row in rows]

    async def update_profile(
        self, author: str, user_id: str, data: AccountProfileUpdateDto
    ) -> tuple[AccountDto, bool]:
        user = await self._lock_target_for_admin(author, user_id)
        changes = {
            field: value
            for field, value in asdict(data).items()
            if value is not None and value != getattr(user, field)
        }
        email_changed = "email" in changes
        for field, value in changes.items():
            setattr(user, field, value)
        if email_changed:
            self._revoke_sessions(user)
        if changes:
            self._session.add(
                AuditEntry(
                    author=author,
                    target="user/" + user_id,
                    change={"profile_fields": list(changes)},
                )
            )
            await self._session.flush()
        return self._account(user), email_changed

    @staticmethod
    def _account(row: Row | UserRow) -> AccountDto:
        return AccountDto(
            id=row.id,
            first_name=row.first_name,
            last_name=row.last_name,
            email=row.email,
            phone=row.phone,
            role=Role(row.role),
            blocked=row.blocked,
            is_verified=row.is_verified,
        )

    async def _lock_target_for_admin(self, author: str, user_id: str) -> UserRow:
        await lock_admin_access(self._session)
        (await self.active_user(author)).require_admin()
        return await self._existing_account(user_id, lock=True)

    async def change(
        self, author: str, user_id: str, role: Role, blocked: bool, reason: str
    ) -> None:
        user = await self._lock_target_for_admin(author, user_id)
        current = self._mapper.to_domain(user)
        another_active_admin = False
        if current.is_active_admin and (blocked or role != Role.ADMIN):
            another_active_admin = await has_other_active_admin(self._session, user_id)
        updated = current.change_access(
            role=role, blocked=blocked, another_active_admin=another_active_admin
        )
        self._session.add(
            AuditEntry(
                author=author,
                target="user/" + user_id,
                change={"role": [user.role, role], "blocked": [user.blocked, blocked]},
                reason=reason,
            )
        )
        user.role, user.blocked = updated.role, updated.blocked
        self._revoke_sessions(user)

    async def credential(self, user_id: str) -> str:
        user = await self._existing_account(user_id, lock=True)
        return user.password_hash

    async def email(self, user_id: str, email: str) -> None:
        user = await self._existing_account(user_id, lock=True)
        user.email = email
        self._revoke_sessions(user)
        await self._session.flush()

    @staticmethod
    def _revoke_sessions(user: UserRow) -> None:
        user.access_version += 1
        user.retained_session_id = None

    async def preferences(
        self, user_id: str, data: PreferencesDto | None
    ) -> PreferencesDto | None:
        user = await self._existing_account(user_id, lock=data is not None)
        if data:
            user.preferences = asdict(data)
        return PreferencesDto(**user.preferences) if user.preferences else None

    async def _existing_account(self, user_id: str, *, lock: bool) -> UserRow:
        user = found(
            await self._session.get(
                UserRow, user_id, with_for_update=lock, populate_existing=True
            )
        )
        require(user.deleted_at is None, RuleCode.NOT_FOUND)
        return user
