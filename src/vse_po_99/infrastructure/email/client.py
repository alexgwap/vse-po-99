from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING, Any

import httpx
from pydantic import BaseModel

from vse_po_99.infrastructure.email import models
from vse_po_99.infrastructure.email.errors import (
    ResendConnectionError,
    api_error_from_response,
)

if TYPE_CHECKING:
    import builtins

    from vse_po_99.config.resend import ResendConfig

logger = logging.getLogger(__name__)


class ResendClient:
    def __init__(self, *, client: httpx.AsyncClient, config: ResendConfig) -> None:
        self._client = client
        self._config = config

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
        attachments: builtins.list[models.AttachmentInput] | None = None,
        tags: builtins.list[models.Tag] | None = None,
        headers: dict[str, str] | None = None,
        scheduled_at: str | None = None,
        idempotency_key: str | None = None,
    ) -> models.SentEmail:
        request = models.SendEmailRequest.model_validate(
            {
                "from": sender,
                "to": to,
                "subject": subject,
                "html": html,
                "text": text,
                "cc": cc,
                "bcc": bcc,
                "reply_to": reply_to,
                "attachments": attachments,
                "tags": tags,
                "headers": headers,
                "scheduled_at": scheduled_at,
            }
        )
        key = idempotency_key or str(uuid.uuid7())
        return await self._request(
            "POST",
            "/emails",
            model=models.SentEmail,
            json=request.model_dump(by_alias=True, exclude_none=True),
            headers={"Idempotency-Key": key},
        )

    async def get(self, email_id: str) -> models.Email:
        return await self._request("GET", f"/emails/{email_id}", model=models.Email)

    async def list(
        self,
        limit: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> models.EmailList:
        params = _params(limit=limit, after=after, before=before)
        return await self._request(
            "GET", "/emails", model=models.EmailList, params=params
        )

    async def update(self, email_id: str, *, scheduled_at: str) -> models.UpdatedEmail:
        return await self._request(
            "PATCH",
            f"/emails/{email_id}",
            model=models.UpdatedEmail,
            json={"scheduled_at": scheduled_at},
        )

    async def cancel(self, email_id: str) -> models.Email:
        return await self._request(
            "POST", f"/emails/{email_id}/cancel", model=models.Email
        )

    async def list_attachments(
        self,
        email_id: str,
        *,
        limit: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> models.AttachmentList:
        params = _params(limit=limit, after=after, before=before)
        return await self._request(
            "GET",
            f"/emails/{email_id}/attachments",
            model=models.AttachmentList,
            params=params,
        )

    async def get_attachment(
        self, email_id: str, attachment_id: str
    ) -> models.RetrievedAttachment:
        return await self._request(
            "GET",
            f"/emails/{email_id}/attachments/{attachment_id}",
            model=models.RetrievedAttachment,
        )

    async def _request[T: BaseModel](
        self, method: str, url: str, *, model: type[T], **kwargs: Any
    ) -> T:
        # Never log kwargs/json/headers here: they carry email bodies (which hold
        # 2FA codes and reset/verify tokens) and the Resend API key/idempotency key.
        try:
            response = await self._client.request(method, url, **kwargs)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Resend API error %d for %s %s", exc.response.status_code, method, url
            )
            raise api_error_from_response(exc) from exc
        except httpx.HTTPError as exc:
            logger.warning("Resend connection error for %s %s: %s", method, url, exc)
            raise ResendConnectionError(str(exc)) from exc
        logger.debug("Resend API %s %s -> %d", method, url, response.status_code)
        return model.model_validate(response.json())


def _params(**kwargs: object) -> dict[str, object]:
    return {key: value for key, value in kwargs.items() if value is not None}
