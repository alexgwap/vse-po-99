from typing import Protocol


class RateLimiterUnavailableError(Exception):
    """The limiter could not check the current budget."""


class RateLimiter(Protocol):
    """Sliding-window rate limiter keyed by endpoint and client identity."""

    async def is_limited(
        self,
        max_requests: int,
        window_seconds: int,
        endpoint: str,
        identity: str,
    ) -> bool: ...
