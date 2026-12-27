import logging
from contextlib import asynccontextmanager

from dishka import make_async_container
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from vse_po_99.config.settings import get_settings
from vse_po_99.controllers.api.rest.client_ip import ClientIPMiddleware
from vse_po_99.controllers.api.rest.middleware import OriginGuard
from vse_po_99.controllers.api.rest.v1.exception_handlers import (
    register_exception_handlers,
)
from vse_po_99.controllers.api.rest.v1.router import build_v1_router
from vse_po_99.infrastructure.events import EventBus
from vse_po_99.infrastructure.logging import setup_logging
from vse_po_99.infrastructure.logging.middleware import RequestIdMiddleware
from vse_po_99.ioc.di import get_providers

_settings = get_settings()
setup_logging(_settings.log)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("API starting up")

    try:
        bus = await app.state.dishka_container.get(EventBus)
        await bus.listen(app.state.dishka_container)
        yield
    finally:
        await app.state.dishka_container.close()
    logger.info("API shutting down")


app = FastAPI(title="Всё по 99", lifespan=lifespan)


@app.get("/healthz", status_code=204, include_in_schema=False, response_class=Response)
async def healthz() -> None:
    pass


app.add_middleware(RequestIdMiddleware, config=_settings.log)

container = make_async_container(
    *get_providers(),
    FastapiProvider(),
)
setup_dishka(container, app)

register_exception_handlers(app)
app.include_router(build_v1_router(_settings.app))


app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.app.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "HEAD", "PUT", "PATCH", "POST", "DELETE"],
    allow_headers=["Content-Type", "Idempotency-Key", "Last-Event-ID"],
)
app.add_middleware(
    OriginGuard,
    allowed_origins=[*_settings.app.cors_origins, _settings.app.api_base_url],
)
app.add_middleware(ClientIPMiddleware, config=_settings.app)
