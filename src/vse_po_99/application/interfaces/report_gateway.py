from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.report import (
        AuditEntryDto,
        OrderQueueDto,
        OrderQueuePageDto,
        ReportPeriodDto,
        SalesReportDto,
    )
    from vse_po_99.domain.user import User


class ReportGateway(Protocol):
    async def counts_snapshot(self) -> tuple[dict[str, int], dict[str, int]]: ...

    async def counts(self, user: User) -> dict: ...
    async def queue(
        self, user: User, screen: str, filters: OrderQueueDto
    ) -> OrderQueuePageDto: ...
    async def report(self, filters: ReportPeriodDto) -> SalesReportDto: ...
    async def audit(self, offset: int) -> list[AuditEntryDto]: ...
