from __future__ import annotations

import logging
import secrets
import time
from typing import TYPE_CHECKING

from redis.exceptions import RedisError

from vse_po_99.application.interfaces.rate_limiter import RateLimiterUnavailableError
from vse_po_99.infrastructure.rate_limiting import scripts

if TYPE_CHECKING:
    from redis.asyncio import Redis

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
        identity: str,
    ) -> bool:
        key = f"req:{endpoint}:{identity}"
        now_ms = int(time.time() * 1000)
        member = secrets.token_hex(8)

        try:
            limited = await self._sliding_window(
                keys=[key],
                args=[now_ms, window_seconds * 1000, max_requests, member],
            )
        except RedisError as exc:
            logger.warning("Rate limit check failed for %s", endpoint, exc_info=True)
            raise RateLimiterUnavailableError from exc

        return bool(limited)
