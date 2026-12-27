from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from decimal import Decimal  # noqa: TC003 - Pydantic reads cached settings annotations
from enum import StrEnum
from zoneinfo import ZoneInfo

from vse_po_99.domain.errors import RuleCode, require

TYUMEN = ZoneInfo("Asia/Yekaterinburg")


class PaymentMethod(StrEnum):
    CASH = "cash"
    TERMINAL = "terminal"
    TRANSFER = "transfer"


type OpeningHours = list[str] | None


@dataclass(frozen=True, slots=True, kw_only=True)
class RestaurantSettings:
    name: str
    phone: str
    address: str
    hours: list[OpeningHours]
    tariffs: dict[str, Decimal]
    minimum: Decimal
    pickup_minimum: Decimal
    payments: list[PaymentMethod]
    horizon: int
    contacts: dict[str, str] = field(default_factory=dict)
    exceptions: dict[str, OpeningHours] = field(default_factory=dict)
    closed: bool = False
    delivery: bool = True
    pickup: bool = True
    preorder_only: bool = False
    announcement: str = ""
    policy: str = ""

    def __post_init__(self) -> None:
        require(len(self.hours) == 7 and any(self.hours), RuleCode.INVALID_WEEK)
        for slot in [*self.hours, *self.exceptions.values()]:
            if slot is not None:
                require(len(slot) == 2 and slot[0] < slot[1], RuleCode.INVALID_HOURS)

    def interval(self, when: datetime) -> tuple[datetime, datetime] | None:
        day = when.astimezone(TYUMEN).date()
        pair = self.exceptions.get(day.isoformat(), self.hours[day.weekday()])
        if pair:
            start, end = pair
            return (
                datetime.combine(day, time.fromisoformat(start), TYUMEN),
                datetime.combine(day, time.fromisoformat(end), TYUMEN),
            )
        return None

    def callback(self, now: datetime) -> datetime | None:
        for i in range(len(self.exceptions) * 7 + 8):
            pair = self.interval(now + timedelta(days=i))
            if pair and now < pair[1]:
                return max(now, pair[0])
        return None

    def check_time(self, now: datetime, when: datetime | None):
        if when:
            pair = self.interval(when)
            require(
                now <= when <= now + timedelta(days=self.horizon),
                RuleCode.OUTSIDE_HORIZON,
            )
            require(pair and pair[0] <= when < pair[1], RuleCode.OUTSIDE_HOURS)
