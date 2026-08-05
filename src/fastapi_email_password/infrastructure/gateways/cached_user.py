from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.interfaces import UserCacheReader, UserGateway
from fastapi_email_password.domain.user import User


class CachedUserGateway(UserGateway):
    """Read-through cache over the DB gateway.

    Only ``read_by_id`` is cached. Writes delegate straight to the DB gateway;
    invalidation is the interactor's job, done after the transaction commits
    (see the cache invalidator interfaces).
    """

    def __init__(self, gateway: UserGateway, cache: UserCacheReader) -> None:
        self._gateway = gateway
        self._cache = cache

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
        return await self._gateway.update(user_id, dto)

    async def set_photo_key(self, user_id: str, key: str | None) -> None:
        await self._gateway.set_photo_key(user_id, key)

    async def delete(self, user_id: str) -> None:
        await self._gateway.delete(user_id)
