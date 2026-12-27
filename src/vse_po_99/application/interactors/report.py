from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    ReportGateway,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.report import (
        AuditEntryDto,
        OrderQueueDto,
        OrderQueuePageDto,
        ReportPeriodDto,
        SalesReportDto,
    )
    from vse_po_99.domain.user import User


class GetOrderCountsInteractor:
    def __init__(self, gateway: ReportGateway) -> None:
        self._gateway = gateway

    async def __call__(self, user: User) -> dict[str, int]:
        user.require_staff()
        return await self._gateway.counts(user)


class GetOrderQueueInteractor:
    def __init__(self, gateway: ReportGateway) -> None:
        self._gateway = gateway

    async def __call__(
        self, dto: OrderQueueDto, screen: str, user: User
    ) -> OrderQueuePageDto:
        user.require_staff()
        return await self._gateway.queue(user, screen, dto)


class GetOrderHistoryInteractor:
    def __init__(self, gateway: ReportGateway) -> None:
        self._gateway = gateway

    async def __call__(self, dto: OrderQueueDto, user: User) -> OrderQueuePageDto:
        return await self._gateway.queue(user, "customer", dto)


class GetSalesReportInteractor:
    def __init__(self, gateway: ReportGateway) -> None:
        self._gateway = gateway

    async def __call__(self, dto: ReportPeriodDto, user: User) -> SalesReportDto:
        user.require_admin()
        return await self._gateway.report(dto)


class ListAuditEntriesInteractor:
    def __init__(self, gateway: ReportGateway) -> None:
        self._gateway = gateway

    async def __call__(self, offset: int, user: User) -> list[AuditEntryDto]:
        user.require_admin()
        return await self._gateway.audit(offset)
