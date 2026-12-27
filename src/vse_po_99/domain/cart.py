from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Self

from vse_po_99.domain.errors import RuleCode, RuleError

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping
    from datetime import datetime
    from decimal import Decimal

MAX_CART_QUANTITY = 999


@dataclass(frozen=True, slots=True, kw_only=True)
class CartLine:
    product: str
    quantity: int
    created_at: datetime | None = field(default=None, compare=False)
    updated_at: datetime | None = field(default=None, compare=False)

    @property
    def removes_item(self) -> bool:
        return self.quantity == 0


@dataclass(frozen=True, slots=True, kw_only=True)
class CartMerge:
    """Transfer an eligible guest basket into the customer's basket."""

    owner: str
    source: str | None

    @classmethod
    def resolve(cls, user_id: str | None, guest_cart_id: str | None) -> Self:
        owner = user_id or guest_cart_id
        if owner is None:
            raise RuleError(RuleCode.BROWSER_REQUIRED)
        source = (
            guest_cart_id
            if user_id and guest_cart_id and guest_cart_id != user_id
            else None
        )
        return cls(owner=owner, source=source)


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderedLine:
    product: str
    quantity: int
    price: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class PriceChange:
    id: str
    was: Decimal
    now: Decimal | None


def repeat_order(
    items: Iterable[OrderedLine], prices: Mapping[str, Decimal]
) -> tuple[list[CartLine], list[PriceChange]]:
    additions = []
    changes = []
    for item in items:
        price = prices.get(item.product)
        if price != item.price:
            changes.append(PriceChange(id=item.product, was=item.price, now=price))
        if price is not None:
            additions.append(
                CartLine(
                    product=item.product, quantity=min(item.quantity, MAX_CART_QUANTITY)
                )
            )
    return additions, changes
