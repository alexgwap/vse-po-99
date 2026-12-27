from __future__ import annotations

import logging
from typing import TYPE_CHECKING, cast

from pydantic import TypeAdapter, ValidationError
from redis.exceptions import RedisError

from vse_po_99.application.errors import RestaurantSettingsUnavailableError
from vse_po_99.domain.errors import RuleError
from vse_po_99.domain.restaurant import RestaurantSettings

if TYPE_CHECKING:
    from redis.asyncio import Redis

    from vse_po_99.config.cache import CacheConfig

logger = logging.getLogger(__name__)


class RestaurantSettingsCacheReadError(Exception):
    """Redis did not return the cached settings or their generation."""


class RedisRestaurantSettingsCache:
    _settings = TypeAdapter(RestaurantSettings)

    def __init__(self, redis: Redis, config: CacheConfig) -> None:
        self._redis = redis
        self._prefix = (
            f"{config.base_prefix}:{config.version_prefix}:restaurant:settings"
        )
        self._generation = f"{self._prefix}:generation"
        self._ttl = config.restaurant_settings_ttl_seconds

    async def get(self, generation: str) -> RestaurantSettings | None:
        try:
            raw = await self._redis.get(self._key(generation))
        except RedisError as exc:
            raise RestaurantSettingsCacheReadError from exc
        if raw is not None:
            try:
                return self._settings.validate_json(raw)
            except ValidationError, RuleError:
                logger.warning("Invalid restaurant settings in cache")
        return None

    async def generation(self) -> str:
        try:
            value = await self._redis.get(self._generation)
            return cast("str | None", value) or "0"
        except RedisError as exc:
            raise RestaurantSettingsCacheReadError from exc

    async def set(self, settings: RestaurantSettings, generation: str) -> None:
        try:
            await self._redis.set(
                self._key(generation),
                self._settings.dump_json(settings),
                ex=self._ttl,
            )
        except RedisError:
            logger.warning("Could not fill restaurant settings cache", exc_info=True)

    async def invalidate(self) -> None:
        try:
            await self._redis.incr(self._generation)
        except RedisError as exc:
            raise RestaurantSettingsUnavailableError from exc

    def _key(self, generation: str) -> str:
        return f"{self._prefix}:value:{generation}"
