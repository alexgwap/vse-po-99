from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal

    from vse_po_99.application.dto.product import ProductCardDto


@dataclass(frozen=True, slots=True, kw_only=True)
class CartItemDto:
    id: str
    quantity: int


@dataclass(frozen=True, slots=True, kw_only=True)
class FavoriteDto:
    id: str
    add: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class FavoritesDto:
    items: list[dict]


@dataclass(frozen=True, slots=True, kw_only=True)
class CartDto(FavoritesDto):
    total: Decimal
    upsell: list[ProductCardDto]


@dataclass(frozen=True, slots=True, kw_only=True)
class RepeatOrderDto:
    cart: CartDto
    changes: list[dict]
