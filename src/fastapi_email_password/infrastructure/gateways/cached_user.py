from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.interfaces import UserCache, UserGateway
from fastapi_email_password.domain.user import User
from fastapi_email_password.infrastructure.gateways.invalidation import (
    PostCommitInvalidator,
)


class CachedUserGateway(UserGateway):
    def __init__(
        self,
        gateway: UserGateway,
        cache: UserCache,
        session: AsyncSession,
    ) -> None:
        self._gateway = gateway
        self._cache = cache
        # Invalidate only once the interactor's transaction commits, so a
        # concurrent reader cannot re-cache the pre-update row (see invalidation).
        self._invalidator = PostCommitInvalidator(session, cache.delete)

    async def read_by_id(self, user_id: str) -> User | None:
        cached = await self._cache.get(user_id)
        if cached is not None:
            return cached
        user = await self._gateway.read_by_id(user_id)
        if user is not None:
            await self._cache.set(user)
        return user

    async def read_by_email(self, email: str) -> User | None:
        return await self._gateway.read_by_email(email)

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[User]:
        return await self._gateway.read_many(limit, offset)

    async def create(
        self,
        user_id: str,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str,
    ) -> User | None:
        return await self._gateway.create(
            user_id, email, password_hash, first_name, last_name
        )

    async def update(self, user_id: str, dto: UserUpdateDto) -> User | None:
        user = await self._gateway.update(user_id, dto)
        self._invalidator.schedule(user_id)
        return user

    async def set_photo_key(self, user_id: str, key: str | None) -> None:
        await self._gateway.set_photo_key(user_id, key)
        self._invalidator.schedule(user_id)

    async def delete(self, user_id: str) -> None:
        await self._gateway.delete(user_id)
        self._invalidator.schedule(user_id)
