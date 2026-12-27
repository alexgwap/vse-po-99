from __future__ import annotations

import logging
from dataclasses import asdict
from typing import TYPE_CHECKING, cast
from uuid import uuid4

from redis.exceptions import RedisError

from vse_po_99.application.interfaces import ProductCache
from vse_po_99.domain.product import Product
from vse_po_99.infrastructure.cache.schemas.product import (
    ProductCacheSchema,
)

if TYPE_CHECKING:
    from redis.asyncio import Redis

    from vse_po_99.config.cache import CacheConfig

logger = logging.getLogger(__name__)


class RedisProductCache(ProductCache):
    def __init__(self, redis: Redis, config: CacheConfig) -> None:
        self._redis = redis
        self._config = config

    async def generation(self, product_id: str) -> str | None:
        try:
            value = await self._redis.get(self._key(product_id, "generation"))
            return cast("str | None", value) or "0"
        except RedisError:
            return None

    async def get(self, product_id: str, generation: str) -> Product | None:
        raw = await self._redis.get(self._key(product_id, generation))
        if raw is None:
            return None
        schema = ProductCacheSchema.model_validate_json(raw)
        return Product(**dict(schema))

    async def set(self, product: Product, generation: str) -> None:
        schema = ProductCacheSchema(**asdict(product))
        await self._redis.set(
            self._key(product.id, generation),
            schema.model_dump_json(),
            ex=self._config.product_ttl_seconds,
        )

    async def delete(self, product_id: str) -> None:
        # A late fill keeps its old generation. Its key expires by TTL.
        try:
            async with self._redis.pipeline() as pipe:
                pipe.set(self._key(product_id, "generation"), uuid4().hex)
                pipe.incr(catalog_generation_key(self._config))
                await pipe.execute()
        except Exception:
            logger.warning(
                "Cache invalidation failed for product %s", product_id, exc_info=True
            )

    def _key(self, product_id: str, suffix: str) -> str:
        return f"{self._config.product_key_prefix}:detail:{product_id}:{suffix}"


def catalog_generation_key(config: CacheConfig) -> str:
    return f"{config.product_key_prefix}:catalog:generation"
