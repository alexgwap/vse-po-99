import logging
import secrets
import time

from redis.asyncio import Redis
from redis.exceptions import RedisError

from fastapi_email_password.infrastructure.rate_limiting import scripts

logger = logging.getLogger(__name__)


class RedisRateLimiter:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis
        self._sliding_window = redis.register_script(scripts.SLIDING_WINDOW)

    async def is_limited(
        self,
        max_requests: int,
        window_seconds: int,
        endpoint: str,
        ip: str,
    ) -> bool:
        key = f"req:{endpoint}:{ip}"
        now_ms = int(time.time() * 1000)
        member = secrets.token_hex(8)

        try:
            limited = await self._sliding_window(
                keys=[key],
                args=[now_ms, window_seconds * 1000, max_requests, member],
            )
        except RedisError:
            logger.warning(
                "Rate limit check failed for %s; allowing", key, exc_info=True
            )
            return False

        return bool(limited)
