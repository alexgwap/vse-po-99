from __future__ import annotations

import logging
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict
from svix.webhooks import Webhook, WebhookVerificationError

from vse_po_99.infrastructure.email.errors import (
    ResendWebhookVerificationError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from vse_po_99.config.resend import ResendConfig

logger = logging.getLogger(__name__)


class ResendEventType(StrEnum):
    SENT = "email.sent"
    DELIVERED = "email.delivered"
    BOUNCED = "email.bounced"
    COMPLAINED = "email.complained"
    FAILED = "email.failed"
    SUPPRESSED = "email.suppressed"


class ResendEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str
    created_at: str
    data: dict[str, Any]


class ResendWebhookVerifier:
    def __init__(self, config: ResendConfig) -> None:
        self._webhook = Webhook(config.webhook_signing_secret.get_secret_value())

    def verify(self, payload: bytes, headers: Mapping[str, str]) -> ResendEvent:
        try:
            data = self._webhook.verify(payload, dict(headers))
        except WebhookVerificationError as exc:
            logger.warning("Resend webhook signature verification failed")
            raise ResendWebhookVerificationError(str(exc)) from exc
        event = ResendEvent.model_validate(data)
        logger.info("Verified Resend webhook event %s", event.type)
        return event
