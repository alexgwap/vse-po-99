from base64 import b64decode, b64encode

from redis.asyncio import Redis  # noqa: TC002 - Dishka reads this annotation


class RedisPhotoUploadStore:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def put(self, key: str, data: bytes) -> None:
        await self._redis.set(f"photo:pending:{key}", b64encode(data), ex=3600)

    async def get(self, key: str) -> bytes | None:
        raw = await self._redis.get(f"photo:pending:{key}")
        return b64decode(raw) if raw is not None else None

    async def delete(self, key: str) -> None:
        await self._redis.delete(f"photo:pending:{key}")
