from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid7

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.cart import CartItemDto
from vse_po_99.application.dto.order import (
    OrderItemDto,
)
from vse_po_99.application.errors import found
from vse_po_99.application.interfaces import OrderGateway
from vse_po_99.domain.errors import RuleCode, RuleError, require
from vse_po_99.domain.order import OrderAction
from vse_po_99.infrastructure.db.gateways.product import (
    ProductDBGateway,  # noqa: TC001 - Dishka reads this annotation
)
from vse_po_99.infrastructure.db.gateways.visibility import visible
from vse_po_99.infrastructure.db.mappers.common import fields
from vse_po_99.infrastructure.db.mappers.order import OrderDBMapper
from vse_po_99.infrastructure.db.models.cart import CartItem
from vse_po_99.infrastructure.db.models.order import (
    Order,
    OrderHistory,
    OrderItem,
)
from vse_po_99.infrastructure.db.models.outbox import Outbox
from vse_po_99.infrastructure.db.models.product import Product

if TYPE_CHECKING:
    from vse_po_99.application.dto.order import (
        CreateOrderDto,
        OrderDto,
        PhoneOrderDto,
    )
    from vse_po_99.domain.access import Role
    from vse_po_99.domain.order import Order as OrderEntity
    from vse_po_99.domain.order import OrderChanged
    from vse_po_99.domain.user import User


class OrderDBGateway(OrderGateway):
    _mapper = OrderDBMapper()

    def __init__(self, session: AsyncSession, products: ProductDBGateway) -> None:
        self._session = session
        self._products = products

    async def prior(self, key: str, fingerprint: str) -> str | None:
        await self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(key)))
        )
        previous = (
            await self._session.execute(
                select(Order.id, Order.fingerprint).where(Order.request_key == key)
            )
        ).one_or_none()
        if previous:
            require(previous.fingerprint == fingerprint, RuleCode.IDEMPOTENCY_CONFLICT)
            return previous.id
        return None

    async def lines(self, order_id: str) -> list[OrderItemDto]:
        return [
            self._mapper.to_item(line)
            for line in await self._session.scalars(
                select(OrderItem)
                .where(OrderItem.ticket == order_id)
                .order_by(OrderItem.product)
            )
        ]

    async def quote(
        self,
        items: tuple[CartItemDto, ...] | None,
        order_id: str | None,
        *,
        cart_owner_id: str | None = None,
    ) -> list[OrderItemDto]:
        if items is None:
            require(cart_owner_id is not None, RuleCode.BROWSER_REQUIRED)
            items = tuple(
                CartItemDto(id=r.product, quantity=r.quantity)
                for r in await self._session.scalars(
                    select(CartItem).where(
                        CartItem.owner == cart_owner_id, ~CartItem.favorite
                    )
                )
            )
        amounts = {i.id: i.quantity for i in items}
        require(0 < len(amounts) == len(items) <= 100, RuleCode.INVALID_ITEMS)
        old = {i.product: i for i in await self.lines(order_id)} if order_id else {}
        stmt = (
            select(Product)
            .where(Product.id.in_(amounts.keys()), visible(), Product.is_active)
            .order_by(Product.id)
            .with_for_update(read=True)
        )
        products = (await self._session.scalars(stmt)).all()
        require(len(products) == len(amounts), RuleCode.UNAVAILABLE)
        parts = await self._products.parts_by_bundle(
            [p.id for p in products if p.kind == "BUNDLE" and p.id not in old]
        )
        result = []
        for p in products:
            previous = old.get(p.id)
            result.append(
                OrderItemDto(
                    product=p.id,
                    name=previous.name if previous else p.name,
                    price=previous.price if previous else p.price,
                    parts=previous.parts if previous else parts.get(p.id, []),
                    quantity=amounts[p.id],
                )
            )
        return result

    async def insert(
        self,
        key: str,
        fingerprint: str,
        dto: CreateOrderDto,
        order: OrderEntity,
        items: list[OrderItemDto],
        phone: bool,
        *,
        user_id: str | None,
        guest_cart_id: str | None,
    ) -> None:
        body = self._mapper.checkout_fields(dto)
        row = Order(
            id=order.id,
            customer=None if phone else user_id,
            guest=None if user_id else guest_cart_id,
            source="phone" if phone else "site",
            request_key=key,
            fingerprint=fingerprint,
            preorder=bool(body["desired"]),
            conditions=asdict(order.settings),
            version=1,
            created=datetime.now(UTC),
            attempts=0,
            subtotal=order.subtotal,
            fee=order.fee,
            status=order.status,
            operator=order.operator,
            **body,
        )
        self._session.add(row)
        await self._session.flush()
        self._session.add_all(
            [OrderItem(ticket=row.id, **asdict(item)) for item in items]
        )
        if not phone:
            await self._session.execute(
                delete(CartItem).where(
                    CartItem.owner == (user_id or guest_cart_id), ~CartItem.favorite
                )
            )

    async def fetch(self, order_id: str, version: int) -> OrderEntity:
        row = await self._session.get(
            Order, order_id, with_for_update=True, populate_existing=True
        )
        row = found(row)
        require(row.version == version, RuleCode.STALE_VERSION)
        return self._mapper.to_domain(row)

    async def replace(
        self, order_id: str, dto: PhoneOrderDto, lines: list[OrderItemDto]
    ) -> dict:
        body = self._mapper.checkout_fields(dto)
        row = found(await self._session.get(Order, order_id))
        before = await self.lines(order_id)
        previous = self._revision_snapshot(row, [asdict(line) for line in before])
        await self._session.execute(
            delete(OrderItem).where(OrderItem.ticket == order_id)
        )
        self._session.add_all(
            [OrderItem(ticket=order_id, **asdict(line)) for line in lines]
        )
        changes = []
        for k in (
            "phone",
            "name",
            "address",
            "desired",
            "kitchen_note",
            "courier_note",
            "payment",
            "cash",
            "method",
        ):
            if getattr(row, k) != body[k]:
                changes.append(k)
                setattr(row, k, body[k])
        row.preorder = bool(row.desired)
        return {
            "fields": changes,
            "before": [asdict(line) for line in before],
            "after": [asdict(line) for line in lines],
            "previous": previous,
        }

    @staticmethod
    def _revision_snapshot(row: Order, items: list[dict]) -> dict:
        return {
            "items": items,
            "name": row.name,
            "phone": row.phone,
            "address": row.address,
            "desired": row.desired.isoformat() if row.desired else None,
            "preorder": row.preorder,
            "kitchen_note": row.kitchen_note,
            "courier_note": row.courier_note,
            "method": row.method,
            "payment": row.payment,
            "consent": True,
            "cash": row.cash,
            "subtotal": row.subtotal,
            "fee": row.fee,
            "conditions": row.conditions,
        }

    async def apply(
        self,
        order: OrderEntity,
        event: OrderChanged,
        data: dict,
        *,
        author_role: Role | None,
    ) -> None:
        row = found(await self._session.get(Order, order.id))
        self._mapper.apply(row, order)
        if event.action == OrderAction.CONFIRM:
            data["previous_time"] = row.desired.isoformat() if row.desired else None
            row.desired = order.desired.astimezone(UTC) if order.desired else None
            row.preorder = row.desired is not None
            data["receive_at"] = row.desired.isoformat() if row.desired else None
        if event.action == OrderAction.MISSED:
            row.attempts += 1
        if event.action == OrderAction.CREATED:
            data["snapshot_version"] = 1
            data["snapshot"] = self._revision_snapshot(row, data["items"])
        if event.action == OrderAction.EDIT:
            changes = data["changes"]
            data["snapshot_version"] = 1
            changes["current"] = self._revision_snapshot(row, changes["after"])
        if event.action in (
            OrderAction.CONFIRM,
            OrderAction.COOK,
            OrderAction.READY,
            OrderAction.DISPATCH,
            OrderAction.COMPLETE,
            OrderAction.ISSUE,
            OrderAction.CANCEL,
        ):
            setattr(row, event.status, event.at)
        self._session.add(
            OrderHistory(
                ticket=row.id,
                version=row.version,
                author=event.author,
                author_role=author_role,
                at=event.at,
                action=event.action,
                details=data
                | {"status": event.status, "subtotal": row.subtotal, "fee": row.fee},
            )
        )
        self._session.add(
            Outbox(
                id=str(uuid7()), ticket=row.id, version=row.version, action=event.action
            )
        )

    async def view(
        self,
        order_id: str,
        user: User | None,
        *,
        staff: bool = False,
        guest_cart_id: str | None = None,
    ) -> OrderDto:
        if staff:
            if user is None:
                raise RuleError(RuleCode.LOGIN_REQUIRED)
            user.require_staff()
        row = found(await self._session.get(Order, order_id))
        require(
            row
            and (
                staff
                or (user is not None and row.customer == user.id)
                or (guest_cart_id is not None and row.guest == guest_cart_id)
            ),
            RuleCode.NOT_FOUND,
        )
        items = await self.lines(order_id)
        if not staff or user is None:
            return self._mapper.customer_view(row, items)
        history = [
            fields(entry)
            for entry in await self._session.scalars(
                select(OrderHistory)
                .where(OrderHistory.ticket == order_id)
                .order_by(OrderHistory.version)
            )
        ]
        return self._mapper.staff_view(row, items, history, user)
