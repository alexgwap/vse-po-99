from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date, datetime
    from decimal import Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class ReportPeriodDto:
    start: date | None = None
    end: date | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderQueueDto(ReportPeriodDto):
    group: str | None = None
    status: str | None = None
    number: int | None = None
    phone: str | None = None
    source: str | None = None
    actual: str | None = None
    method: str | None = None
    sort: str | None = None
    date_by: str = "created"
    offset: int = 0
    limit: int = 24


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderQueuePageDto:
    items: list[dict]
    counts: dict[str, int]
    total: int
    expected_cash: Decimal | None
    received_cash: Decimal | None


@dataclass(frozen=True, slots=True, kw_only=True)
class SalesReportDto:
    start: datetime
    end_exclusive: datetime
    as_of: datetime
    currency: str
    duration_unit: str
    filters: dict
    current: dict[str, int]
    orders: int
    revenue: Decimal
    average: Decimal
    source: list[dict]
    method: list[dict]
    payment: list[dict]
    hour: list[dict]
    day: list[dict]
    operator: list[dict]
    products: list[dict]
    courier_cash: list[dict]
    payments_by_staff: list[dict]
    repeat_customers: int
    staff: list[dict]
    cancelled: list[dict]
    load: list[dict]
    confirmation: float | None
    cooking: float | None
    delivery: float | None
    call_wait: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class AuditEntryDto:
    id: int
    author: str
    at: datetime
    target: str
    change: dict
    reason: str | None
