import logging

from dishka import FromDishka
from dishka.integrations.taskiq import inject

from vse_po_99.application.interfaces import EmailGateway
from vse_po_99.config.settings import Settings
from vse_po_99.infrastructure.email.errors import ResendAPIError
from vse_po_99.infrastructure.email.templates import (
    CONFIRM_EMAIL,
    EMAIL_CHANGE_CODE,
    LOGIN_CODE,
    RESET_PASSWORD,
    VERIFICATION_CODE,
)
from vse_po_99.infrastructure.tasks.broker import broker

logger = logging.getLogger(__name__)

# 4xx client errors from Resend are permanent (bad address, auth, validation):
# there is no point retrying, so we swallow them; everything else re-raises so
# SmartRetryMiddleware backs off and retries.
_PERMANENT_STATUSES = {400, 401, 403, 422}


@broker.task(
    task_name="send_email_confirmation",
    retry_on_error=True,
    max_retries=3,
)
@inject(patch_module=True)
async def send_confirmation(
    idempotency_key: str,
    email: str,
    token: str,
    settings: FromDishka[Settings],
    email_client: FromDishka[EmailGateway],
):
    url = f"{settings.app.email_confirmation_base_url}/{token}"
    text, html = CONFIRM_EMAIL.render(url)
    try:
        await email_client.send(
            sender=settings.resend.sender,
            to=email,
            subject=CONFIRM_EMAIL.subject,
            text=text,
            html=html,
            idempotency_key=idempotency_key,
        )
    except ResendAPIError as exc:
        if exc.status_code in _PERMANENT_STATUSES:
            logger.warning("Dropping confirmation email: permanent %d", exc.status_code)
            return
        raise
    logger.info("Sent confirmation email")


@broker.task(
    task_name="send_2fa_email",
    retry_on_error=True,
    max_retries=3,
)
@inject(patch_module=True)
async def send_2fa(
    idempotency_key: str,
    email: str,
    code: str,
    settings: FromDishka[Settings],
    email_client: FromDishka[EmailGateway],
    *,
    email_change: bool | None = None,
):
    # Jobs queued by an older worker API did not distinguish the two code types.
    template = VERIFICATION_CODE
    if email_change is not None:
        template = EMAIL_CHANGE_CODE if email_change else LOGIN_CODE
    text, html = template.render(code)
    try:
        await email_client.send(
            sender=settings.resend.sender,
            to=email,
            subject=template.subject,
            text=text,
            html=html,
            idempotency_key=idempotency_key,
        )
    except ResendAPIError as exc:
        if exc.status_code in _PERMANENT_STATUSES:
            logger.warning("Dropping 2FA email: permanent %d", exc.status_code)
            return
        raise
    logger.info("Sent 2FA email")


@broker.task(
    task_name="send_reset_email",
    retry_on_error=True,
    max_retries=3,
)
@inject(patch_module=True)
async def send_password_reset(
    idempotency_key: str,
    email: str,
    token: str,
    settings: FromDishka[Settings],
    email_client: FromDishka[EmailGateway],
):
    url = f"{settings.app.app_base_url}{settings.app.password_reset_path}/{token}"
    text, html = RESET_PASSWORD.render(url)
    try:
        await email_client.send(
            sender=settings.resend.sender,
            to=email,
            subject=RESET_PASSWORD.subject,
            text=text,
            html=html,
            idempotency_key=idempotency_key,
        )
    except ResendAPIError as exc:
        if exc.status_code in _PERMANENT_STATUSES:
            logger.warning("Dropping reset email: permanent %d", exc.status_code)
            return
        raise
    logger.info("Sent password reset email")
