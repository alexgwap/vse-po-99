from dataclasses import asdict

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.interfaces import UserGateway
from fastapi_email_password.domain.user import User as UserEntity
from fastapi_email_password.infrastructure.db.mappers.user import UserDBMapper
from fastapi_email_password.infrastructure.db.models.user import User


class UserDBGateway(UserGateway):
    _mapper = UserDBMapper()

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        user_id: str,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str,
    ) -> UserEntity | None:
        if await self.read_by_email(email):
            return None
        user = User(
            id=user_id,
            email=email,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
        )
        self._session.add(user)
        await self._session.flush()
        return self._mapper.to_domain(user)

    async def read_by_id(self, user_id: str) -> UserEntity | None:
        model = await self._get_model(user_id)
        return self._mapper.to_domain(model) if model is not None else None

    async def read_by_email(self, email: str) -> UserEntity | None:
        stmt = select(User).where(User.email == email)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._mapper.to_domain(model) if model is not None else None

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[UserEntity]:
        stmt = select(User).offset(offset).limit(limit)
        result = await self._session.execute(stmt)
        return [self._mapper.to_domain(model) for model in result.scalars().all()]

    async def update(self, user_id: str, dto: UserUpdateDto) -> UserEntity | None:
        model = await self._get_model(user_id)
        if model is None:
            return None
        for field, value in asdict(dto).items():
            if value is not None:
                setattr(model, field, value)
        await self._session.flush()
        return self._mapper.to_domain(model)

    async def delete(self, user_id: str) -> None:
        await self._session.execute(delete(User).where(User.id == user_id))

    async def set_photo_key(self, user_id: str, key: str | None) -> None:
        model = await self._get_model(user_id)
        if model is None:
            return
        model.photo_key = key
        await self._session.flush()

    async def _get_model(self, user_id: str) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
