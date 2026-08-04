import logging

from dishka import make_async_container
from dishka.integrations.taskiq import setup_dishka

from fastapi_email_password.config.settings import get_settings
from fastapi_email_password.infrastructure.logging import setup_logging
from fastapi_email_password.infrastructure.tasks import (
    email,  # noqa: F401
    photo,  # noqa: F401
)
from fastapi_email_password.infrastructure.tasks.broker import broker
from fastapi_email_password.ioc.di import get_providers

setup_logging(get_settings().log)
logging.getLogger(__name__).info("Taskiq worker container initialised")

container = make_async_container(*get_providers())
setup_dishka(container, broker)

__all__ = ["broker"]
