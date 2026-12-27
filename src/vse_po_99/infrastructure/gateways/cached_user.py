from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.interfaces import UserGateway

if TYPE_CHECKING:
    from vse_po_99.application.dto.user import UserCreateDto, UserUpdateDto
    from vse_po_99.application.interfaces import UserCacheReader
    from vse_po_99.domain.user import User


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
        generation = await self._cache.generation(user_id)
        if generation is None:
            return await self._gateway.read_by_id(user_id)
        cached = await self._cache.get(user_id, generation)
        if cached is not None:
            return cached
        user = await self._gateway.read_by_id(user_id)
        if user is not None:
            await self._cache.set(user, generation)
        return user

    async def read_by_email(self, email: str) -> User | None:
        return await self._gateway.read_by_email(email)

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[User]:
        return await self._gateway.read_many(limit, offset)

    async def create(
        self,
        user_id: str,
        dto: UserCreateDto,
    ) -> User | None:
        return await self._gateway.create(user_id, dto)

    async def update(self, user_id: str, dto: UserUpdateDto) -> User | None:
        return await self._gateway.update(user_id, dto)

    async def delete(self, user_id: str) -> None:
        await self._gateway.delete(user_id)
