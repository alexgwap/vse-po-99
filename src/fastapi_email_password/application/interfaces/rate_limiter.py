from typing import Protocol


class RateLimiter(Protocol):
    """Sliding-window rate limiter keyed by endpoint and client IP."""

    async def is_limited(
        self,
        max_requests: int,
        window_seconds: int,
        endpoint: str,
        ip: str,
    ) -> bool: ...
