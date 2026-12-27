from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.cart import CartItemDto
    from vse_po_99.application.dto.order import (
        CreateOrderDto,
        OrderDto,
        OrderItemDto,
        PhoneOrderDto,
    )
    from vse_po_99.domain.access import Role
    from vse_po_99.domain.order import Order, OrderChanged
    from vse_po_99.domain.user import User


class OrderReader(Protocol):
    async def view(
        self,
        order_id: str,
        user: User | None,
        *,
        staff: bool = False,
        guest_cart_id: str | None = None,
    ) -> OrderDto: ...


class OrderWriter(Protocol):
    async def prior(self, key: str, fingerprint: str) -> str | None: ...

    async def quote(
        self,
        items: tuple[CartItemDto, ...] | None,
        order_id: str | None,
        *,
        cart_owner_id: str | None = None,
    ) -> list[OrderItemDto]: ...

    async def insert(
        self,
        key: str,
        fingerprint: str,
        dto: CreateOrderDto,
        order: Order,
        items: list[OrderItemDto],
        phone: bool,
        *,
        user_id: str | None,
        guest_cart_id: str | None,
    ) -> None: ...

    async def fetch(self, order_id: str, version: int) -> Order: ...

    async def apply(
        self,
        order: Order,
        event: OrderChanged,
        data: dict,
        *,
        author_role: Role | None,
    ) -> None: ...

    async def replace(
        self, order_id: str, dto: PhoneOrderDto, lines: list[OrderItemDto]
    ) -> dict: ...


class OrderGateway(OrderReader, OrderWriter, Protocol): ...
