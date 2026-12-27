from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.interfaces import RestaurantGateway
from vse_po_99.infrastructure.cache.restaurant import (
    RestaurantSettingsCacheReadError,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.restaurant import ContentDto, SaveContentDto
    from vse_po_99.domain.restaurant import RestaurantSettings
    from vse_po_99.infrastructure.cache.restaurant import (
        RedisRestaurantSettingsCache,
    )
    from vse_po_99.infrastructure.db.gateways.restaurant import RestaurantDBGateway


class CachedRestaurantGateway(RestaurantGateway):
    def __init__(
        self, gateway: RestaurantDBGateway, cache: RedisRestaurantSettingsCache
    ) -> None:
        self._gateway = gateway
        self._cache = cache

    async def conditions(self) -> RestaurantSettings:
        try:
            generation = await self._cache.generation()
            cached = await self._cache.get(generation)
            if cached is not None:
                return cached

            # A miss after invalidation must wait for the settings transaction.
            await self._gateway.lock_conditions_for_read()
            generation = await self._cache.generation()
        except RestaurantSettingsCacheReadError:
            return await self._gateway.conditions()

        settings = await self._gateway.conditions()
        await self._cache.set(settings, generation)
        return settings

    async def configure(self, author: str, settings: RestaurantSettings) -> None:
        await self._gateway.configure(author, settings)
        # The database write lock remains held until the interactor commits.
        await self._cache.invalidate()

    async def content(
        self, internal: bool, *, slug: str | None = None, kinds: tuple[str, ...] = ()
    ) -> list[ContentDto]:
        return await self._gateway.content(internal, slug=slug, kinds=kinds)

    async def save_content(self, author: str, dto: SaveContentDto) -> ContentDto:
        return await self._gateway.save_content(author, dto)
