from taskiq import SmartRetryMiddleware
from taskiq_aio_pika import AioPikaBroker, Queue

from vse_po_99.config.settings import get_settings
from vse_po_99.infrastructure.logging.taskiq_middleware import (
    RequestIdTaskiqMiddleware,
)

_settings = get_settings()

broker = AioPikaBroker(
    str(_settings.rabbit.url),
    delay_queue=Queue(name="taskiq.delay"),
).with_middlewares(
    RequestIdTaskiqMiddleware(),
    SmartRetryMiddleware(
        default_retry_count=3,
        default_delay=3,
        use_jitter=True,
        use_delay_exponent=True,
        max_delay_exponent=20,
    ),
)
