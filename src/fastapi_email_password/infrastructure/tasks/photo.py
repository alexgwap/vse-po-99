import logging

from dishka import FromDishka
from dishka.integrations.taskiq import inject
from PIL import Image, UnidentifiedImageError

from fastapi_email_password.application.interfaces import (
    ImageConverter,
    ObjectReader,
    ObjectWriter,
)
from fastapi_email_password.infrastructure.tasks.broker import broker

logger = logging.getLogger(__name__)

_WEBP = "image/webp"


@broker.task(
    task_name="process_photo",
    retry_on_error=True,
    max_retries=3,
)
@inject
async def process_photo(
    key: str,
    reader: FromDishka[ObjectReader],
    writer: FromDishka[ObjectWriter],
    converter: FromDishka[ImageConverter],
):
    # Idempotent by S3 object state: a second run (retry or duplicate kick)
    # sees an already-webp object and does nothing. Transient S3/IO errors
    # propagate so SmartRetryMiddleware backs off; an unprocessable image is
    # a permanent failure and is swallowed rather than retried forever.
    meta = await reader.head(key)
    if meta is None or meta.content_type == _WEBP:
        logger.debug("Skipping photo %s: missing or already webp", key)
        return
    data = await reader.get(key)
    if data is None:
        logger.debug("Skipping photo %s: object disappeared before read", key)
        return
    try:
        webp = await converter.to_webp(data)
    except UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError:
        logger.warning("Dropping unprocessable image %s (permanent failure)", key)
        return
    await writer.put(key, webp, _WEBP)
    logger.info("Converted photo %s to webp", key)
