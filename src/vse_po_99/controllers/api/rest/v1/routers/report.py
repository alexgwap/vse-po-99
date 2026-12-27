from typing import Annotated, Literal

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Path, Query

from vse_po_99.application.dto.report import OrderQueueDto, ReportPeriodDto
from vse_po_99.application.interactors.report import (
    GetOrderCountsInteractor,
    GetOrderHistoryInteractor,
    GetOrderQueueInteractor,
    GetSalesReportInteractor,
    ListAuditEntriesInteractor,
)
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    error_responses,
)
from vse_po_99.controllers.api.rest.v1.schemas.report import (
    AuditEntryResponse,
    OrderHistoryResponse,
    OrderQueueRequest,
    QueueResponse,
    ReportPeriodRequest,
    SalesReportResponse,
)

reports_router = APIRouter(
    tags=["report"], route_class=DishkaRoute, responses=error_responses
)
staff_reports_router = APIRouter(
    tags=["report"], route_class=DishkaRoute, responses=error_responses
)
admin_reports_router = APIRouter(
    tags=["report"], route_class=DishkaRoute, responses=error_responses
)


@staff_reports_router.get(
    "/queues/{screen}",
    response_model=QueueResponse,
    summary="Прочитать рабочую очередь",
)
async def queue(
    screen: Annotated[
        Literal["operator", "kitchen", "delivery"],
        Path(description="Рабочий экран, определяющий группы и набор полей карточки."),
    ],
    filters: Annotated[OrderQueueRequest, Query()],
    user: CurrentUserDep,
    interactor: FromDishka[GetOrderQueueInteractor],
):
    return QueueResponse.model_validate(
        await interactor(OrderQueueDto(**filters.model_dump()), screen, user),
        from_attributes=True,
    )


@reports_router.get(
    "/orders", response_model=OrderHistoryResponse, summary="Прочитать свои заказы"
)
async def history(
    user: CurrentUserDep,
    interactor: FromDishka[GetOrderHistoryInteractor],
    group: Annotated[
        Literal["active", "history"] | None,
        Query(description="Активные заказы или завершённая история."),
    ] = None,
    offset: int = Query(0, ge=0, description="Число пропущенных заказов."),
    sort: Annotated[
        Literal["recent", "oldest", "updated"] | None,
        Query(description="От новых, от старых или по последнему обновлению."),
    ] = None,
):
    return OrderHistoryResponse.model_validate(
        await interactor(OrderQueueDto(group=group, offset=offset, sort=sort), user),
        from_attributes=True,
    )


@admin_reports_router.get(
    "/report",
    response_model=SalesReportResponse,
    summary="Получить отчёт о продажах",
)
async def report(
    period: Annotated[ReportPeriodRequest, Query()],
    user: CurrentUserDep,
    interactor: FromDishka[GetSalesReportInteractor],
):
    return SalesReportResponse.model_validate(
        await interactor(ReportPeriodDto(**period.model_dump()), user),
        from_attributes=True,
    )


@admin_reports_router.get(
    "/audit",
    response_model=list[AuditEntryResponse],
    summary="Прочитать административный аудит",
)
async def audit(
    user: CurrentUserDep,
    interactor: FromDishka[ListAuditEntriesInteractor],
    offset: int = Query(0, ge=0, description="Число пропущенных записей аудита."),
):
    return [
        AuditEntryResponse.model_validate(item, from_attributes=True)
        for item in await interactor(offset, user)
    ]


@staff_reports_router.get(
    "/counts",
    response_model=dict[str, int],
    summary="Получить счётчики рабочих очередей",
)
async def counts(
    user: CurrentUserDep, interactor: FromDishka[GetOrderCountsInteractor]
):
    return await interactor(user)
