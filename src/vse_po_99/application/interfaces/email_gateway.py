from typing import Protocol


class SentEmail(Protocol):
    id: str


class EmailGateway(Protocol):
    """Only the delivery contract used by the Identity mail tasks."""

    async def send(
        self,
        *,
        sender: str,
        to: str,
        subject: str,
        text: str,
        idempotency_key: str,
        html: str | None = None,
    ) -> SentEmail: ...
