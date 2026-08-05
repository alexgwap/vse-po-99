import logging

from redis.asyncio import Redis

from fastapi_email_password.application.interfaces.user_cache import UserCache
from fastapi_email_password.config.cache import CacheConfig
from fastapi_email_password.domain.user import User
from fastapi_email_password.infrastructure.cache.schemas.user import UserCacheSchema

logger = logging.getLogger(__name__)


class RedisUserCache(UserCache):
    def __init__(self, redis: Redis, config: CacheConfig) -> None:
        self._redis = redis
        self._config = config

    async def get(self, user_id: str) -> User | None:
        raw = await self._redis.get(self._key(user_id))
        if raw is None:
            return None
        schema = UserCacheSchema.model_validate_json(raw)
        return User(**schema.model_dump())

    async def set(self, user: User) -> None:
        schema = UserCacheSchema(
            id=user.id,
            email=user.email,
            password_hash=user.password_hash,
            first_name=user.first_name,
            last_name=user.last_name,
            is_verified=user.is_verified,
            photo_key=user.photo_key,
        )
        await self._redis.set(
            self._key(user.id),
            schema.model_dump_json(),
            ex=self._config.user_ttl_seconds,
        )

    async def delete(self, user_id: str) -> None:
        # Best-effort invalidation: a failed delete is bounded staleness (until
        # TTL), never a failed request on an already-committed write.
        try:
            await self._redis.delete(self._key(user_id))
        except Exception:
            logger.warning(
                "Cache invalidation failed for user %s", user_id, exc_info=True
            )

    def _key(self, suffix: str) -> str:
        return f"{self._config.user_prefix}:{suffix}"
