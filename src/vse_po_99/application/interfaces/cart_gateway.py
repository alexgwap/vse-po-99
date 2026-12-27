from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.cart import (
        CartDto,
        FavoritesDto,
        RepeatOrderDto,
    )
    from vse_po_99.application.dto.order import OrderItemDto


class CartGateway(Protocol):
    async def merge(self, user_id: str | None, guest_cart_id: str | None) -> str: ...

    async def cart(self, owner: str) -> CartDto: ...

    async def favorites(self, owner: str) -> FavoritesDto: ...

    async def set_item(
        self, owner: str, product_id: str, quantity: int, favorite: bool
    ) -> None: ...

    async def repeat(self, owner: str, items: list[OrderItemDto]) -> RepeatOrderDto: ...
