import logging
import uuid

from taskiq import AsyncBroker

from fastapi_email_password.infrastructure.logging.context import get_request_id
from fastapi_email_password.infrastructure.logging.taskiq_middleware import (
    REQUEST_ID_LABEL,
)
from fastapi_email_password.infrastructure.tasks.email import (
    send_2fa,
    send_confirmation,
    send_password_reset,
)
from fastapi_email_password.infrastructure.tasks.photo import (
    process_photo as process_photo_task,
)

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

    async def send_2fa(self, email: str, code: str) -> None:
        logger.info("Enqueuing 2FA email task")
        kicker = self._kicker(send_2fa)
        # dishka's @inject supplies settings/email_client; taskiq's stubs still
        # list them as required kiq args, so the overload never matches.
        await kicker.kiq(  # type: ignore[call-overload]
            idempotency_key=_get_uuid7(), email=email, code=code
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

    async def process_photo(self, key: str) -> None:
        logger.info("Enqueuing photo processing task for key %s", key)
        kicker = self._kicker(process_photo_task)
        # The key is the idempotency anchor: reprocessing is a no-op once the
        # object is already webp (see the task body).
        await kicker.kiq(key=key)  # type: ignore[call-overload]


def _get_uuid7() -> str:
    return str(uuid.uuid7())
