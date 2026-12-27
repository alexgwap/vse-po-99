from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import delete, select

from vse_po_99.application.errors import UserNotFoundError
from vse_po_99.application.interfaces import UserGateway
from vse_po_99.infrastructure.db.gateways.user_locks import (
    has_other_active_admin,
    lock_admin_access,
)
from vse_po_99.infrastructure.db.mappers.user import UserDBMapper
from vse_po_99.infrastructure.db.models.address import Address
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.cart import CartItem
from vse_po_99.infrastructure.db.models.user import User

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from vse_po_99.application.dto.user import UserCreateDto, UserUpdateDto
    from vse_po_99.domain.user import User as UserEntity


class UserDBGateway(UserGateway):
    _mapper = UserDBMapper()

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        user_id: str,
        dto: UserCreateDto,
    ) -> UserEntity | None:
        if await self.read_by_email(dto.email):
            return None
        user = User(id=user_id, **asdict(dto))
        self._session.add(user)
        await self._session.flush()
        return self._mapper.to_domain(user)

    async def read_by_id(self, user_id: str) -> UserEntity | None:
        model = await self._get_model(user_id)
        return self._mapper.to_domain(model) if model is not None else None

    async def read_by_email(self, email: str) -> UserEntity | None:
        stmt = select(User).where(User.email == email, User.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._mapper.to_domain(model) if model is not None else None

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[UserEntity]:
        stmt = select(User).where(User.deleted_at.is_(None)).offset(offset).limit(limit)
        result = await self._session.execute(stmt)
        return [self._mapper.to_domain(model) for model in result.scalars().all()]

    async def update(self, user_id: str, dto: UserUpdateDto) -> UserEntity | None:
        model = await self._session.get(
            User, user_id, with_for_update=True, populate_existing=True
        )
        if model is None or model.deleted_at is not None:
            return None
        values = asdict(dto)
        retained = values.pop("retain_session_id")
        if dto.password_hash is not None or dto.email is not None:
            model.access_version += 1
            model.retained_session_id = (
                retained if dto.password_hash is not None else None
            )
        for field, value in values.items():
            if value is not None:
                setattr(model, field, value)
        await self._session.flush()
        return self._mapper.to_domain(model)

    async def delete(self, user_id: str) -> None:
        await lock_admin_access(self._session)
        row = await self._session.get(
            User, user_id, with_for_update=True, populate_existing=True
        )
        if row is None:
            raise UserNotFoundError()
        if row.deleted_at is not None:
            return
        current = self._mapper.to_domain(row)
        deleted = current.delete_account(
            datetime.now(UTC),
            another_active_admin=(
                current.is_active_admin
                and await has_other_active_admin(self._session, user_id)
            ),
        )
        row.email = deleted.email
        row.first_name = deleted.first_name
        row.last_name = deleted.last_name
        row.phone = deleted.phone
        row.preferences = None
        row.password_hash = deleted.password_hash
        row.is_verified = deleted.is_verified
        row.blocked = deleted.blocked
        row.access_version = deleted.access_version
        row.retained_session_id = deleted.retained_session_id
        row.deleted_at = deleted.deleted_at
        await self._session.execute(delete(Address).where(Address.customer == user_id))
        await self._session.execute(delete(CartItem).where(CartItem.owner == user_id))
        self._session.add(
            AuditEntry(
                author=user_id, target="user/" + user_id, change={"deleted": True}
            )
        )

    async def _get_model(self, user_id: str) -> User | None:
        stmt = select(User).where(User.id == user_id, User.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def lock_user(self, user_id: str) -> UserEntity | None:
        user = await self._session.get(
            User, user_id, with_for_update=True, populate_existing=True
        )
        return (
            self._mapper.to_domain(user)
            if user is not None and user.deleted_at is None
            else None
        )
