from contextlib import asynccontextmanager

from dishka import make_async_container
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI

from fastapi_email_password.config.ioc.di import get_providers
from fastapi_email_password.presentation.api.rest.v1.exception_handlers import (
    register_exception_handlers,
)
from fastapi_email_password.presentation.api.rest.v1.router import v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await app.state.dishka_container.close()


app = FastAPI(lifespan=lifespan)

container = make_async_container(
    *get_providers(),
    FastapiProvider(),
)
setup_dishka(container, app)

register_exception_handlers(app)
app.include_router(v1_router)
