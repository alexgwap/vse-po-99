from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from vse_po_99.application.dto.order import (
    OrderQuoteDto,
    PhoneOrderDto,
)
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    AddressGateway,
    CartGateway,
    OrderGateway,
    OrderPublisher,
    OrderReader,
    RestaurantGateway,
    TransactionManager,
    UUIDGenerator,
)
from vse_po_99.domain.errors import RuleCode, RuleError, require
from vse_po_99.domain.order import (
    FulfillmentMethod,
    Order,
    OrderAction,
    OrderChanged,
    validate_checkout,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.order import (
        CancelOrderDto,
        CompleteOrderDto,
        ConfirmOrderDto,
        CreateOrderDto,
        EditOrderDto,
        OrderDto,
        OrderItemDto,
        OrderVersionDto,
    )
    from vse_po_99.domain.restaurant import RestaurantSettings
    from vse_po_99.domain.user import User


class GetOrderInteractor:
    def __init__(self, gateway: OrderReader) -> None:
        self._gateway = gateway

    async def __call__(
        self, order_id: str, user: User | None, guest_cart_id: str | None = None
    ) -> OrderDto:
        return await self._gateway.view(order_id, user, guest_cart_id=guest_cart_id)


class GetStaffOrderInteractor:
    def __init__(self, gateway: OrderReader) -> None:
        self._gateway = gateway

    async def __call__(self, order_id: str, user: User) -> OrderDto:
        user.require_staff()
        return await self._gateway.view(order_id, user, staff=True)


def _subtotal(
    settings: RestaurantSettings,
    dto: CreateOrderDto,
    items: list[OrderItemDto],
    *,
    existing: bool = False,
) -> Decimal:
    total = sum((item.price * item.quantity for item in items), Decimal(0))
    validate_checkout(
        settings,
        method=dto.method,
        subtotal=total,
        payment=dto.payment,
        cash=dto.cash,
        exact=dto.exact,
        consent=dto.consent,
        has_address=dto.address is not None,
        desired=dto.desired,
        existing=existing,
    )
    return total


class CreateOrderInteractor:
    def __init__(
        self,
        gateway: OrderGateway,
        restaurant: RestaurantGateway,
        cart: CartGateway,
        addresses: AddressGateway,
        trx: TransactionManager,
        publisher: OrderPublisher,
        uuid_generator: UUIDGenerator,
    ) -> None:
        self._gateway = gateway
        self._restaurant = restaurant
        self._cart = cart
        self._addresses = addresses
        self._trx = trx
        self._publisher = publisher
        self._uuid_generator = uuid_generator

    async def __call__(
        self,
        dto: CreateOrderDto,
        key: str,
        user: User | None,
        *,
        preview: bool = False,
        guest_cart_id: str | None = None,
    ) -> OrderDto | OrderQuoteDto:
        items = dto.items if isinstance(dto, PhoneOrderDto) else None
        phone = items is not None
        user_id = user.id if user else None
        if phone:
            if user is None:
                raise RuleError(RuleCode.LOGIN_REQUIRED)
            user.require_staff()
        owner = user_id or guest_cart_id
        if owner is None:
            raise RuleError(RuleCode.BROWSER_REQUIRED)
        key = f"{owner}:{phone}:{key}"
        body: dict[str, object] = dict(asdict(dto))
        body.pop("items", None)
        if dto.cash is not None:
            # Preserve the fingerprint of orders created with whole-ruble cash.
            body["cash"] = (
                int(dto.cash)
                if dto.cash == dto.cash.to_integral_value()
                else format(dto.cash, ".2f")
            )
        item_payload = [asdict(item) for item in items] if items else None
        fingerprint = hashlib.sha256(
            json.dumps([body, item_payload], sort_keys=True, default=str).encode()
        ).hexdigest()
        if not preview and (previous := await self._gateway.prior(key, fingerprint)):
            return await self._gateway.view(
                previous, user, staff=phone, guest_cart_id=guest_cart_id
            )
        if dto.address_id:
            require(not phone and not dto.address, RuleCode.MANUAL_ADDRESS_REQUIRED)
            if user is None:
                raise RuleError(RuleCode.LOGIN_REQUIRED)
            address = await self._addresses.read(user.id, dto.address_id)
            dto = replace(dto, address=address, address_id=None)
        settings = await self._restaurant.conditions()
        if not phone:
            owner = await self._cart.merge(user_id, guest_cart_id)
        lines = await self._gateway.quote(
            items, None, cart_owner_id=None if phone else owner
        )
        subtotal = _subtotal(settings, dto, lines)
        fee = Decimal(0) if dto.method == FulfillmentMethod.PICKUP else None
        if preview:
            return OrderQuoteDto(items=lines, subtotal=subtotal, fee=fee)
        order = Order(
            id=str(self._uuid_generator()),
            version=0,
            settings=settings,
            method=dto.method,
            subtotal=subtotal,
            payment=dto.payment,
            cash=dto.cash,
            fee=fee,
            operator=user_id if phone else None,
        )
        await self._gateway.insert(
            key,
            fingerprint,
            dto,
            order,
            lines,
            phone,
            user_id=user_id,
            guest_cart_id=guest_cart_id,
        )
        event = OrderChanged(
            action=OrderAction.CREATED,
            author=user_id,
            status=order.status,
            at=datetime.now(UTC),
        )
        await self._gateway.apply(
            order,
            event,
            {"consent": True, "items": [asdict(line) for line in lines]},
            author_role=user.role if user else None,
        )
        await self._trx.commit()
        await self._publisher.after_commit(order.id)
        return await self._gateway.view(
            order.id, user, staff=phone, guest_cart_id=guest_cart_id
        )


class _OrderCommand:
    """Load under a row lock and notify only after the history and outbox commit."""

    def __init__(
        self, gateway: OrderGateway, trx: TransactionManager, publisher: OrderPublisher
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._publisher = publisher

    async def _load(self, dto: OrderVersionDto, user: User) -> Order:
        user.require_staff()
        return await self._gateway.fetch(dto.id, dto.version)

    async def _save(
        self, order: Order, event: OrderChanged, user: User, **details: object
    ) -> OrderDto:
        await self._gateway.apply(order, event, details, author_role=user.role)
        await self._trx.commit()
        await self._publisher.after_commit(order.id)
        return await self._gateway.view(order.id, user, staff=True)


class ClaimOrderInteractor(_OrderCommand):
    async def __call__(self, dto: OrderVersionDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.claim(user.id, user.role)
        return await self._save(order, event, user)


class ReleaseOrderInteractor(_OrderCommand):
    async def __call__(self, dto: OrderVersionDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.release(user.id, user.role)
        return await self._save(order, event, user)


class RecordMissedCallInteractor(_OrderCommand):
    async def __call__(self, dto: OrderVersionDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.missed_call(user.id, user.role)
        return await self._save(order, event, user)


class StartCookingInteractor(_OrderCommand):
    async def __call__(self, dto: OrderVersionDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.start_cooking(user.id, user.role)
        return await self._save(order, event, user)


class MarkOrderReadyInteractor(_OrderCommand):
    async def __call__(self, dto: OrderVersionDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.mark_ready(user.id, user.role)
        return await self._save(order, event, user)


class DispatchOrderInteractor(_OrderCommand):
    async def __call__(self, dto: OrderVersionDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.dispatch(user.id, user.role)
        return await self._save(order, event, user)


class CompleteDeliveryInteractor(_OrderCommand):
    async def __call__(self, dto: CompleteOrderDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.complete_delivery(
            user.id, user.role, paid=dto.paid, actual=dto.actual
        )
        return await self._save(order, event, user, paid=dto.paid, actual=dto.actual)


class IssuePickupInteractor(_OrderCommand):
    async def __call__(self, dto: CompleteOrderDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.issue_pickup(user.id, user.role, paid=dto.paid, actual=dto.actual)
        return await self._save(order, event, user, paid=dto.paid, actual=dto.actual)


class CancelOrderInteractor(_OrderCommand):
    async def __call__(self, dto: CancelOrderDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.cancel(user.id, user.role, reason=dto.reason)
        return await self._save(order, event, user, reason=dto.reason)


class ConfirmOrderInteractor(_OrderCommand):
    async def __call__(self, dto: ConfirmOrderDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        event = order.confirm(
            user.id,
            user.role,
            agreed=dto.agreed,
            tariff=dto.tariff,
            custom_fee=dto.custom_fee,
            reason=dto.reason,
            receive_at=dto.receive_at,
            as_soon_as_possible=dto.as_soon_as_possible,
        )
        return await self._save(
            order,
            event,
            user,
            agreed=dto.agreed,
            tariff=dto.tariff,
            custom_fee=dto.custom_fee,
            reason=dto.reason,
            as_soon_as_possible=dto.as_soon_as_possible,
        )


class EditOrderInteractor(_OrderCommand):
    async def __call__(self, dto: EditOrderDto, user: User) -> OrderDto:
        order = await self._load(dto, user)
        body = dto.order
        require(body.address_id is None, RuleCode.MANUAL_ADDRESS_REQUIRED)
        lines = await self._gateway.quote(body.items, order.id)
        subtotal = _subtotal(order.settings, body, lines, existing=True)
        event = order.edit(
            user.id,
            user.role,
            method=body.method,
            subtotal=subtotal,
            payment=body.payment,
            cash=body.cash,
            agreed=dto.agreed,
            tariff=dto.tariff,
            custom_fee=dto.custom_fee,
            reason=dto.reason,
        )
        changes = await self._gateway.replace(order.id, body, lines)
        return await self._save(
            order,
            event,
            user,
            changes=changes,
            reason=dto.reason,
            agreed=dto.agreed,
            tariff=dto.tariff,
            custom_fee=dto.custom_fee,
        )


class DispatchOrdersInteractor:
    def __init__(
        self, dispatch: DispatchOrderInteractor, trx: TransactionManager
    ) -> None:
        self._dispatch = dispatch
        self._trx = trx

    async def __call__(self, items: list[OrderVersionDto], user: User) -> list[dict]:
        user.require_staff()
        results = []
        for item in items:
            try:
                row = await self._dispatch(item, user)
                results.append({"id": item.id, "version": row.version})
            except RuleError as exc:
                await self._trx.rollback()
                results.append({"id": item.id, "error": exc.code.value})
        return results
