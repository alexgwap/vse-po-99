import hashlib
import secrets

from redis.asyncio import Redis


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
        user_id = await self._redis.get(redis_key)
        return user_id if user_id is not None else None

    async def consume(self, token: str) -> str | None:
        redis_key = self._build_token_key(token)
        user_id = await self._redis.getdel(redis_key)
        return user_id if user_id is not None else None

    def _build_token_key(self, raw_token: str) -> str:
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        return f"{self._namespace}:{token_hash}"
