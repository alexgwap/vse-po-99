from __future__ import annotations

import logging
from typing import TYPE_CHECKING, cast
from uuid import uuid4

from pydantic import ValidationError
from redis.exceptions import RedisError

from vse_po_99.application.interfaces.user_cache import UserCache
from vse_po_99.domain.user import User
from vse_po_99.infrastructure.cache.schemas.user import UserCacheSchema

if TYPE_CHECKING:
    from redis.asyncio import Redis

    from vse_po_99.config.cache import CacheConfig

logger = logging.getLogger(__name__)

_SET_CURRENT_PROFILE = """
if (redis.call('GET', KEYS[1]) or '0') == ARGV[1] then
    redis.call('SET', KEYS[2], ARGV[2], 'EX', ARGV[3])
end
"""


class RedisUserCache(UserCache):
    def __init__(self, redis: Redis, config: CacheConfig) -> None:
        self._redis = redis
        self._config = config

    async def generation(self, user_id: str) -> str | None:
        try:
            value = await self._redis.get(self._key(user_id, "generation"))
            return cast("str | None", value) or "0"
        except RedisError:
            return None

    async def get(self, user_id: str, generation: str) -> User | None:
        try:
            raw = await self._redis.get(self._key(user_id, generation))
            if raw is None:
                return None
            schema = UserCacheSchema.model_validate_json(raw)
        except RedisError, ValidationError:
            return None
        return User(password_hash="", **schema.model_dump())

    async def set(self, user: User, generation: str) -> None:
        schema = UserCacheSchema(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            is_verified=user.is_verified,
            blocked=user.blocked,
            phone=user.phone,
            role=user.role,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
        try:
            await self._redis.eval(
                _SET_CURRENT_PROFILE,
                2,
                self._key(user.id, "generation"),
                self._key(user.id, generation),
                generation,
                schema.model_dump_json(),
                self._config.user_ttl_seconds,
            )
        except RedisError:
            return

    async def delete(self, user_id: str) -> None:
        try:
            previous = await self._redis.set(
                self._key(user_id, "generation"), uuid4().hex, get=True
            )
            await self._redis.delete(
                self._key(user_id, cast("str | None", previous) or "0")
            )
        except RedisError:
            logger.warning(
                "Cache invalidation failed for user %s", user_id, exc_info=True
            )

    def _key(self, user_id: str, suffix: str) -> str:
        return f"{self._config.user_key_prefix}:profile:v3:{user_id}:{suffix}"
