from taskiq import SmartRetryMiddleware
from taskiq_aio_pika import AioPikaBroker

from fastapi_email_password.config.settings import get_settings
from fastapi_email_password.infrastructure.logging.taskiq_middleware import (
    RequestIdTaskiqMiddleware,
)

_settings = get_settings()

broker = AioPikaBroker(str(_settings.rabbit.url)).with_middlewares(
    RequestIdTaskiqMiddleware(),
    SmartRetryMiddleware(
        default_retry_count=3,
        default_delay=3,
        use_jitter=True,
        use_delay_exponent=True,
        max_delay_exponent=20,
    ),
)
