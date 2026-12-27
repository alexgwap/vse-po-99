from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.infrastructure.email.models import SentEmail

if TYPE_CHECKING:
    from redis.asyncio import Redis


class RedisMailbox:
    """Local delivery for the developer's mailbox."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def send(
        self,
        *,
        sender: str,
        to: str,
        subject: str,
        text: str,
        idempotency_key: str,
        html: str | None = None,
    ) -> SentEmail:
        await self._redis.set(f"demo:mail:{to}", text, ex=300)
        return SentEmail(id=idempotency_key)
