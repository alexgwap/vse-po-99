from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

from vse_po_99.domain.restaurant import PaymentMethod, RestaurantSettings

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class RestaurantSettingsDto:
    name: str
    phone: str
    address: str
    contacts: dict[str, str]
    hours: list[list[str] | None]
    exceptions: dict[str, list[str] | None]
    tariffs: dict[str, Decimal]
    minimum: Decimal
    pickup_minimum: Decimal
    payments: list[str]
    horizon: int
    closed: bool
    delivery: bool
    pickup: bool
    preorder_only: bool
    announcement: str
    policy: str

    @classmethod
    def from_json(cls, data: dict) -> RestaurantSettingsDto:
        fields = dict(data)
        fields["tariffs"] = {
            key: Decimal(str(value)) for key, value in data["tariffs"].items()
        }
        fields["minimum"] = Decimal(str(data["minimum"]))
        fields["pickup_minimum"] = Decimal(str(data["pickup_minimum"]))
        return cls(**fields)

    def to_domain(self) -> RestaurantSettings:
        return RestaurantSettings(
            name=self.name,
            phone=self.phone,
            address=self.address,
            contacts=self.contacts,
            hours=self.hours,
            exceptions=self.exceptions,
            tariffs=self.tariffs,
            minimum=self.minimum,
            pickup_minimum=self.pickup_minimum,
            payments=[PaymentMethod(method) for method in self.payments],
            horizon=self.horizon,
            closed=self.closed,
            delivery=self.delivery,
            pickup=self.pickup,
            preorder_only=self.preorder_only,
            announcement=self.announcement,
            policy=self.policy,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class SaveContentDto:
    id: str | None
    kind: str
    title: str
    slug: str
    body: str | None
    target: str | None
    position: int
    upsell: bool
    enabled: bool
    starts: datetime | None
    ends: datetime | None
    products: list[str]


@dataclass(frozen=True, slots=True, kw_only=True)
class ContentDto(SaveContentDto):
    photo: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class HomeDto:
    conditions: RestaurantSettings
    callback: datetime | None
    content: list[ContentDto]
