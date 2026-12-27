from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx


class ResendError(Exception):
    """Base class for all Resend client errors."""


class ResendAPIError(ResendError):
    def __init__(
        self, *, status_code: int, code: str | None = None, message: str = ""
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"{status_code} {code or ''}: {message}".strip())


class ResendConnectionError(ResendError):
    """Raised when the request never got a response (timeout, DNS, etc.)."""


class ResendWebhookVerificationError(ResendError):
    """Raised when a webhook signature fails verification."""


def api_error_from_response(exc: httpx.HTTPStatusError) -> ResendAPIError:
    response = exc.response
    code: str | None = None
    message = response.text
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        code = body.get("name")
        message = body.get("message", message)
    return ResendAPIError(status_code=response.status_code, code=code, message=message)
