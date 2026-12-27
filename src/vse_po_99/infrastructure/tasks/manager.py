from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING

from vse_po_99.infrastructure.logging.context import get_request_id
from vse_po_99.infrastructure.logging.taskiq_middleware import (
    REQUEST_ID_LABEL,
)
from vse_po_99.infrastructure.tasks.email import (
    send_2fa,
    send_confirmation,
    send_password_reset,
)
from vse_po_99.infrastructure.tasks.photo import (
    process_photo as process_photo_task,
)

if TYPE_CHECKING:
    from taskiq import AsyncBroker

logger = logging.getLogger(__name__)


class TaskiqTaskManager:
    def __init__(self, broker: AsyncBroker):
        self._broker = broker

    def _kicker(self, task):
        # Carry the current request id into the task's labels so the worker can
        # correlate its logs with the API request that enqueued the work.
        return (
            task.kicker()
            .with_broker(self._broker)
            .with_labels(**{REQUEST_ID_LABEL: get_request_id()})
        )

    async def send_2fa(
        self, email: str, code: str, *, email_change: bool = False
    ) -> None:
        logger.info("Enqueuing 2FA email task")
        kicker = self._kicker(send_2fa)
        # dishka's @inject supplies settings/email_client; taskiq's stubs still
        # list them as required kiq args, so the overload never matches.
        await kicker.kiq(  # type: ignore[call-overload]
            idempotency_key=_get_uuid7(),
            email=email,
            code=code,
            email_change=email_change,
        )

    async def send_confirmation(self, email: str, token: str) -> None:
        logger.info("Enqueuing email confirmation task")
        kicker = self._kicker(send_confirmation)
        await kicker.kiq(  # type: ignore[call-overload]
            idempotency_key=_get_uuid7(), email=email, token=token
        )

    async def send_password_reset(self, email: str, token: str) -> None:
        logger.info("Enqueuing password reset email task")
        kicker = self._kicker(send_password_reset)
        await kicker.kiq(  # type: ignore[call-overload]
            idempotency_key=_get_uuid7(), email=email, token=token
        )

    async def process_photo(
        self, key: str, kind: str, resource_id: str, author: str
    ) -> None:
        kicker = self._kicker(process_photo_task)
        await kicker.kiq(  # type: ignore[call-overload]
            key=key, kind=kind, resource_id=resource_id, author=author
        )


def _get_uuid7() -> str:
    return str(uuid.uuid7())
