from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.infrastructure.email import models


class EmailGateway(Protocol):
    """Outbound email port.

    Speaks the provider's rich models directly: they are transport payloads,
    not domain entities, so they cross the port unmapped.
    """

    async def send(
        self,
        *,
        sender: str,
        to: models.EmailAddress,
        subject: str,
        html: str | None = None,
        text: str | None = None,
        cc: models.EmailAddress | None = None,
        bcc: models.EmailAddress | None = None,
        reply_to: models.EmailAddress | None = None,
        attachments: list[models.AttachmentInput] | None = None,
        tags: list[models.Tag] | None = None,
        headers: dict[str, str] | None = None,
        scheduled_at: str | None = None,
        idempotency_key: str | None = None,
    ) -> models.SentEmail: ...

    async def get(self, email_id: str) -> models.Email: ...

    async def list(
        self,
        limit: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> models.EmailList: ...

    async def update(
        self, email_id: str, *, scheduled_at: str
    ) -> models.UpdatedEmail: ...

    async def cancel(self, email_id: str) -> models.Email: ...

    async def list_attachments(
        self,
        email_id: str,
        *,
        limit: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> models.AttachmentList: ...

    async def get_attachment(
        self, email_id: str, attachment_id: str
    ) -> models.RetrievedAttachment: ...
