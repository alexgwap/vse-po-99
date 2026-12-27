from __future__ import annotations

from dataclasses import asdict
from datetime import UTC
from typing import TYPE_CHECKING

from vse_po_99.application.dto.order import (
    CustomerOrderDto,
    OrderItemDto,
    StaffOrderDto,
)
from vse_po_99.application.dto.restaurant import RestaurantSettingsDto
from vse_po_99.domain.order import (
    FulfillmentMethod,
    OrderStatus,
)
from vse_po_99.domain.order import Order as OrderEntity
from vse_po_99.domain.restaurant import PaymentMethod

if TYPE_CHECKING:
    from vse_po_99.application.dto.order import (
        CreateOrderDto,
    )
    from vse_po_99.domain.user import User
    from vse_po_99.infrastructure.db.models.order import Order, OrderItem


class OrderDBMapper:
    def to_domain(self, row: Order) -> OrderEntity:
        return OrderEntity(
            id=row.id,
            version=row.version,
            settings=RestaurantSettingsDto.from_json(row.conditions).to_domain(),
            method=FulfillmentMethod(row.method),
            subtotal=row.subtotal,
            payment=PaymentMethod(row.payment),
            cash=row.cash,
            status=OrderStatus(row.status),
            operator=row.operator,
            courier=row.courier,
            fee=row.fee,
            actual=PaymentMethod(row.actual) if row.actual is not None else None,
            desired=row.desired,
            created_at=row.created,
            updated_at=row.updated_at,
        )

    def checkout_fields(self, dto: CreateOrderDto) -> dict:
        return {
            "phone": dto.phone,
            "name": dto.name,
            "address": asdict(dto.address) if dto.address else None,
            "desired": dto.desired.astimezone(UTC) if dto.desired else None,
            "kitchen_note": dto.kitchen_note,
            "courier_note": dto.courier_note,
            "payment": dto.payment,
            "cash": dto.cash,
            "method": dto.method,
        }

    def apply(self, row: Order, order: OrderEntity) -> None:
        row.version = order.version + 1
        row.method = order.method
        row.subtotal = order.subtotal
        row.payment = order.payment
        row.cash = order.cash
        row.status = order.status
        row.operator = order.operator
        row.courier = order.courier
        row.fee = order.fee
        row.actual = order.actual

    def to_item(self, row: OrderItem) -> OrderItemDto:
        return OrderItemDto(
            product=row.product,
            name=row.name,
            price=row.price,
            quantity=row.quantity,
            parts=row.parts,
        )

    def customer_view(self, row: Order, items: list[OrderItemDto]) -> CustomerOrderDto:
        settings = RestaurantSettingsDto.from_json(row.conditions).to_domain()
        return CustomerOrderDto(
            **self._summary(row),
            items=items,
            restaurant_phone=settings.phone,
            pickup_point=settings.address,
            callback=settings.callback(row.created),
            notice=(
                "Чтобы изменить или отменить заказ, позвоните нам до начала "
                "приготовления"
            ),
        )

    def staff_view(
        self, row: Order, items: list[OrderItemDto], history: list[dict], user: User
    ) -> StaffOrderDto:
        return StaffOrderDto(
            **self._summary(row),
            items=items,
            history=history,
            operator=row.operator,
            courier=row.courier,
            actions=self.to_domain(row).actions(user.id, user.role),
            phone=row.phone,
            address=row.address,
            name=row.name,
            cash=row.cash,
            courier_note=row.courier_note,
            attempts=row.attempts,
            source=row.source,
            kitchen_note=row.kitchen_note,
        )

    def _summary(self, row: Order) -> dict:
        return {
            "id": row.id,
            "number": row.number,
            "status": row.status,
            "desired": row.desired,
            "method": row.method,
            "created": row.created,
            "updated_at": row.updated_at,
            "version": row.version,
            "preorder": row.preorder,
            "subtotal": row.subtotal,
            "fee": row.fee,
            "total": None if row.fee is None else row.fee + row.subtotal,
            "payment": row.payment,
            "actual": row.actual,
        }
