from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.photo import UploadIntent


class UploadIntentStore(Protocol):
    """One-time record of a pending upload; ``consume`` reads-and-invalidates."""

    async def create(self, intent: UploadIntent) -> None: ...

    async def consume(self, key: str) -> UploadIntent | None: ...
