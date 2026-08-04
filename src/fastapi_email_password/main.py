import logging
from contextlib import asynccontextmanager

from dishka import make_async_container
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI

from fastapi_email_password.config.settings import get_settings
from fastapi_email_password.controllers.api.rest.v1.exception_handlers import (
    register_exception_handlers,
)
from fastapi_email_password.controllers.api.rest.v1.router import v1_router
from fastapi_email_password.infrastructure.logging import setup_logging
from fastapi_email_password.infrastructure.logging.middleware import RequestIdMiddleware
from fastapi_email_password.ioc.di import get_providers

_settings = get_settings()
setup_logging(_settings.log)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("API starting up")
    yield
    logger.info("API shutting down")
    await app.state.dishka_container.close()


app = FastAPI(lifespan=lifespan)
app.add_middleware(RequestIdMiddleware, config=_settings.log)

container = make_async_container(
    *get_providers(),
    FastapiProvider(),
)
setup_dishka(container, app)

register_exception_handlers(app)
app.include_router(v1_router)
