from __future__ import annotations

from dataclasses import asdict
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.cart import (
    CartDto,
    FavoritesDto,
    RepeatOrderDto,
)
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka reads this annotation
    CartGateway,
    PublicUrlBuilder,
)
from vse_po_99.domain.cart import (
    MAX_CART_QUANTITY,
    CartLine,
    CartMerge,
    OrderedLine,
    repeat_order,
)
from vse_po_99.domain.errors import RuleCode, require
from vse_po_99.infrastructure.db.gateways.user_locks import lock_existing_account
from vse_po_99.infrastructure.db.gateways.visibility import live, visible
from vse_po_99.infrastructure.db.mappers.product import ProductDBMapper
from vse_po_99.infrastructure.db.models.cart import CartItem
from vse_po_99.infrastructure.db.models.product import Product
from vse_po_99.infrastructure.db.models.restaurant import (
    Content,
    SectionProduct,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.order import OrderItemDto


class CartDBGateway(CartGateway):
    def __init__(self, session: AsyncSession, urls: PublicUrlBuilder) -> None:
        self._session = session
        self._urls = urls

    _mapper = ProductDBMapper()

    async def merge(self, user_id: str | None, guest_cart_id: str | None) -> str:
        merge = CartMerge.resolve(user_id, guest_cart_id)
        if user_id is not None:
            await lock_existing_account(self._session, user_id)
        for key in sorted({merge.owner, merge.source or merge.owner}):
            await self._session.execute(
                select(func.pg_advisory_xact_lock(func.hashtext(key)))
            )
        if merge.source is not None:
            rows = (
                await self._session.execute(
                    select(CartItem.product, CartItem.favorite, CartItem.quantity)
                    .join(Product, Product.id == CartItem.product)
                    .where(CartItem.owner == merge.source, visible(), Product.is_active)
                    .order_by(Product.id)
                    .with_for_update(read=True, of=Product)
                )
            ).all()
            await self._upsert(
                [
                    {
                        "owner": merge.owner,
                        "product": product,
                        "favorite": favorite,
                        "quantity": qty,
                    }
                    for product, favorite, qty in rows
                ],
                add=True,
            )
            if rows:
                # Both the cart and favorites for each available product were copied.
                await self._session.execute(
                    delete(CartItem).where(
                        CartItem.owner == merge.source,
                        CartItem.product.in_({row.product for row in rows}),
                    )
                )
        return merge.owner

    async def _upsert(self, items: list[dict], *, add: bool) -> None:
        if not items:
            return
        stmt = insert(CartItem).values(items)
        quantity = (
            func.least(MAX_CART_QUANTITY, CartItem.quantity + stmt.excluded.quantity)
            if add
            else stmt.excluded.quantity
        )
        await self._session.execute(
            stmt.on_conflict_do_update(
                index_elements=[CartItem.owner, CartItem.product, CartItem.favorite],
                set_={"quantity": quantity},
                where=~CartItem.favorite if add else None,
            )
        )

    async def set_item(
        self, owner: str, product_id: str, quantity: int, favorite: bool
    ) -> None:
        line = CartLine(product=product_id, quantity=quantity)
        if line.removes_item:
            await self._session.execute(
                delete(CartItem).where(
                    CartItem.owner == owner,
                    CartItem.product == line.product,
                    CartItem.favorite == favorite,
                )
            )
            return
        stmt = (
            select(Product.id)
            .where(Product.id == line.product, visible())
            .with_for_update(read=True)
        )
        require(
            await self._session.scalar(
                stmt if favorite else stmt.where(Product.is_active)
            ),
            RuleCode.UNAVAILABLE,
        )
        await self._upsert(
            [
                {
                    "owner": owner,
                    "product": line.product,
                    "favorite": favorite,
                    "quantity": line.quantity,
                }
            ],
            add=False,
        )

    async def _items(self, owner: str, favorite: bool) -> list[dict]:
        rows = await self._session.execute(
            select(
                Product,
                CartItem.quantity,
                CartItem.created_at,
                CartItem.updated_at,
                visible(),
            )
            .join(CartItem, CartItem.product == Product.id)
            .where(CartItem.owner == owner, CartItem.favorite == favorite)
            .order_by(Product.id)
        )
        items = []
        for p, quantity, created_at, updated_at, shown in rows:
            line = CartLine(
                product=p.id,
                quantity=quantity,
                created_at=created_at,
                updated_at=updated_at,
            )
            items.append(
                (
                    asdict(self._mapper.to_card(p, self._urls))
                    if shown
                    else {"id": p.id, "is_active": False}
                )
                | {
                    "quantity": line.quantity,
                    "subtotal": line.quantity * p.price
                    if shown and p.is_active
                    else None,
                }
            )
        return items

    async def favorites(self, owner: str) -> FavoritesDto:
        return FavoritesDto(items=await self._items(owner, True))

    async def cart(self, owner: str) -> CartDto:
        items = await self._items(owner, False)
        upsell = (
            select(Product)
            .where(
                visible(),
                Product.is_active,
                Product.id.in_(
                    select(SectionProduct.product)
                    .join(Content)
                    .where(live(), Content.upsell)
                ),
            )
            .order_by(Product.price, Product.id)
        )
        return CartDto(
            items=items,
            total=sum((i["subtotal"] or Decimal(0) for i in items), Decimal(0)),
            upsell=[
                self._mapper.to_card(p, self._urls)
                for p in await self._session.scalars(upsell)
            ],
        )

    async def repeat(self, owner: str, items: list[OrderItemDto]) -> RepeatOrderDto:
        prices = dict(
            (
                await self._session.execute(
                    select(Product.id, Product.price)
                    .where(
                        Product.id.in_([item.product for item in items]),
                        visible(),
                        Product.is_active,
                    )
                    .order_by(Product.id)
                    .with_for_update(read=True)
                )
            )
            .tuples()
            .all()
        )
        additions, changes = repeat_order(
            (
                OrderedLine(
                    product=item.product, quantity=item.quantity, price=item.price
                )
                for item in items
            ),
            prices,
        )
        await self._upsert(
            [
                {
                    "owner": owner,
                    "favorite": False,
                    "product": line.product,
                    "quantity": line.quantity,
                }
                for line in additions
            ],
            add=True,
        )
        return RepeatOrderDto(
            cart=await self.cart(owner), changes=[asdict(change) for change in changes]
        )
