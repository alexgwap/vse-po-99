from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime  # noqa: TC003 - Polyfactory reads this annotation
from decimal import Decimal  # noqa: TC003 - Polyfactory reads this annotation
from typing import TYPE_CHECKING

from vse_po_99.application.dto.address import (
    AddressDto,  # noqa: TC001 - Polyfactory reads this annotation
)
from vse_po_99.domain.order import (
    FulfillmentMethod,  # noqa: TC001 - Polyfactory reads this annotation
)
from vse_po_99.domain.restaurant import (
    PaymentMethod,  # noqa: TC001 - Polyfactory reads this annotation
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.cart import CartItemDto
    from vse_po_99.domain.order import (
        OrderAction,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOrderDto:
    name: str
    phone: str
    method: FulfillmentMethod
    address: AddressDto | None
    address_id: str | None
    kitchen_note: str | None
    courier_note: str | None
    payment: PaymentMethod
    cash: Decimal | None
    exact: bool
    consent: bool
    desired: datetime | None


@dataclass(frozen=True, slots=True, kw_only=True)
class PhoneOrderDto(CreateOrderDto):
    items: tuple[CartItemDto, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderVersionDto:
    id: str
    version: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfirmOrderDto(OrderVersionDto):
    agreed: bool
    tariff: str | None
    custom_fee: Decimal | None
    reason: str | None
    receive_at: datetime | None
    as_soon_as_possible: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class EditOrderDto(OrderVersionDto):
    agreed: bool
    tariff: str | None
    custom_fee: Decimal | None
    reason: str
    order: PhoneOrderDto


@dataclass(frozen=True, slots=True, kw_only=True)
class CompleteOrderDto(OrderVersionDto):
    actual: PaymentMethod
    paid: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class CancelOrderDto(OrderVersionDto):
    reason: str


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderItemDto:
    product: str
    name: str
    price: Decimal
    quantity: int
    parts: list[dict]


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderQuoteDto:
    items: list[OrderItemDto]
    subtotal: Decimal
    fee: Decimal | None


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderDto:
    id: str
    number: int
    status: str
    desired: datetime | None
    method: str
    created: datetime
    updated_at: datetime
    version: int
    preorder: bool
    subtotal: Decimal
    fee: Decimal | None
    total: Decimal | None
    payment: str
    actual: str | None
    items: list[OrderItemDto]


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerOrderDto(OrderDto):
    restaurant_phone: str
    pickup_point: str
    callback: datetime | None
    notice: str


@dataclass(frozen=True, slots=True, kw_only=True)
class StaffOrderDto(OrderDto):
    operator: str | None
    courier: str | None
    actions: list[OrderAction]
    phone: str
    address: dict | None
    name: str
    cash: Decimal | None
    courier_note: str | None
    attempts: int
    source: str
    kitchen_note: str | None
    history: list[dict]
