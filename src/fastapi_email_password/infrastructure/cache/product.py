import logging

from redis.asyncio import Redis

from fastapi_email_password.application.interfaces import ProductCache
from fastapi_email_password.config.cache import CacheConfig
from fastapi_email_password.domain.product import Product
from fastapi_email_password.infrastructure.cache.schemas.product import (
    ProductCacheSchema,
)

logger = logging.getLogger(__name__)


class RedisProductCache(ProductCache):
    def __init__(self, redis: Redis, config: CacheConfig) -> None:
        self._redis = redis
        self._config = config

    async def get(self, product_id: str) -> Product | None:
        raw = await self._redis.get(self._key(product_id))
        if raw is None:
            return None
        schema = ProductCacheSchema.model_validate_json(raw)
        return Product(**schema.model_dump())

    async def set(self, product: Product) -> None:
        schema = ProductCacheSchema(
            id=product.id,
            owner_id=product.owner_id,
            name=product.name,
            price=product.price,
            photo_key=product.photo_key,
        )
        await self._redis.set(
            self._key(product.id),
            schema.model_dump_json(),
            ex=self._config.product_ttl_seconds,
        )

    async def delete(self, product_id: str) -> None:
        # Best-effort invalidation: a failed delete is bounded staleness (until
        # TTL), never a failed request on an already-committed write.
        try:
            await self._redis.delete(self._key(product_id))
        except Exception:
            logger.warning(
                "Cache invalidation failed for product %s", product_id, exc_info=True
            )

    def _key(self, suffix: str) -> str:
        return f"{self._config.product_prefix}:{suffix}"
