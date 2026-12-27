import asyncio
import json

from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from vse_po_99.application.interactors.auth import AuthenticateInteractor
from vse_po_99.application.interfaces import ReportGateway
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.schemas.common import error_responses
from vse_po_99.domain.errors import RuleCode, RuleError
from vse_po_99.infrastructure.events import Signals

events = APIRouter(route_class=DishkaRoute)


async def check(container, token):
    async with container() as scope:
        auth = await scope.get(AuthenticateInteractor)
        identity = await auth.identify(token) if token else None
        if identity is None:
            raise RuleError(RuleCode.LOGIN_REQUIRED)
        _, user = identity
        user.require_staff()
        return user.id, user.role, user.access_version


async def load_counts(container):
    async with container() as scope:
        reader = await scope.get(ReportGateway)
        return await reader.counts_snapshot()


@events.get(
    "/events",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Снимки счётчиков и сигналы об изменениях заказов",
            "content": {
                "text/event-stream": {
                    "schema": {"type": "string"},
                    "example": (
                        'event: sync\ndata: {"mine": 0}\n\n'
                        "id: 0190aabb-1234-7000-8000-0123456789ab\n"
                        "event: order\n"
                        'data: {"schema":1,"id":"0190aabb-1234-7000-8000-0123456789ab",'
                        '"ticket":"0190aabb-4321-7000-8000-0123456789ab",'
                        '"version":1,"action":"created"}\n\n'
                    ),
                }
            },
        },
        401: error_responses[401],
        403: error_responses[403],
    },
    summary="Подписаться на события рабочих очередей",
    description=(
        "Требуется действующая сессия сотрудника. Событие `sync` содержит "
        "счётчики, а `order` сообщает UUID заказа, версию и действие. "
        "После `order` или переподключения прочитайте актуальную очередь. "
        "Сервер не воспроизводит прошлые события по Last-Event-ID."
    ),
)
async def updates(request: Request):
    container = request.app.state.dishka_container
    settings = await container.get(Settings)
    token = request.cookies.get(settings.session.cookie_name)
    original = await check(container, token)
    signals = await container.get(Signals)

    async def stream():
        async with signals.watch() as queue:
            try:
                while True:
                    access = await check(container, token)
                    if access != original:
                        return
                    counts = await signals.counts(
                        access[0], lambda: load_counts(container)
                    )
                    yield f"event: sync\ndata: {json.dumps(counts)}\n\n"
                    try:
                        event = await asyncio.wait_for(queue.get(), 15)
                    except TimeoutError:
                        continue
                    access = await check(container, token)
                    if access != original:
                        return
                    payload = json.dumps(event)
                    yield f"id: {event['id']}\nevent: order\ndata: {payload}\n\n"
            except RuleError:
                return

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store, no-transform"},
    )
