from __future__ import annotations

import hashlib
import secrets
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from redis.asyncio import Redis

_REPLACE_SCRIPT = """
local cooldown = tonumber(ARGV[3])
if cooldown > 0 and redis.call('EXISTS', KEYS[3]) == 1 then
    return 0
end

local previous_key = redis.call('GET', KEYS[2])
if previous_key then
    redis.call('DEL', previous_key)
end
redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[2])
redis.call('SET', KEYS[2], KEYS[1], 'EX', ARGV[2])
if cooldown > 0 then
    redis.call('SET', KEYS[3], '1', 'EX', cooldown)
end
return 1
"""


class RedisOneTimeTokenStore:
    def __init__(self, redis: Redis, namespace: str, ttl: int) -> None:
        self._redis = redis
        self._namespace = namespace
        self._ttl = ttl

    async def create(self, user_id: str) -> str:
        raw_token = secrets.token_urlsafe(32)
        redis_key = self._build_token_key(raw_token)
        await self._redis.setex(redis_key, self._ttl, user_id)
        return raw_token

    async def peek(self, token: str) -> str | None:
        redis_key = self._build_token_key(token)
        return cast("str | None", await self._redis.get(redis_key))

    async def consume(self, token: str) -> str | None:
        redis_key = self._build_token_key(token)
        return cast("str | None", await self._redis.getdel(redis_key))

    def _build_token_key(self, raw_token: str) -> str:
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        return f"{self._namespace}:{token_hash}"


class RedisEmailLinkTokenStore(RedisOneTimeTokenStore):
    """Keep one active token per user within this email-link namespace."""

    def __init__(
        self, redis: Redis, namespace: str, ttl: int, cooldown_seconds: int = 0
    ) -> None:
        super().__init__(redis, namespace, ttl)
        self._cooldown_seconds = cooldown_seconds
        self._replace_script = redis.register_script(_REPLACE_SCRIPT)

    async def create(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        await self._replace(user_id, token, cooldown_seconds=0)
        return token

    async def create_if_allowed(self, user_id: str) -> str | None:
        token = secrets.token_urlsafe(32)
        if await self._replace(user_id, token, self._cooldown_seconds):
            return token
        return None

    async def _replace(self, user_id: str, token: str, cooldown_seconds: int) -> bool:
        return bool(
            await self._replace_script(
                keys=[
                    self._build_token_key(token),
                    f"{self._namespace}:current:{user_id}",
                    f"{self._namespace}:cooldown:{user_id}",
                ],
                args=[user_id, self._ttl, cooldown_seconds],
            )
        )

    async def invalidate(self, user_id: str) -> None:
        await self._redis.eval(
            """
        local current=redis.call('GET',KEYS[1])
        if current then redis.call('DEL',current,KEYS[1]) end
        return 1
        """,
            1,
            f"{self._namespace}:current:{user_id}",
        )
