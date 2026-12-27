from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import uuid4, uuid7

import pytest_asyncio
from polyfactory import Use
from polyfactory.factories import DataclassFactory
from sqlalchemy import select

from vse_po_99.application.dto.address import AddressDto
from vse_po_99.application.dto.order import (
    ConfirmOrderDto,
    CreateOrderDto,
    OrderVersionDto,
)
from vse_po_99.application.interactors.order import (
    ConfirmOrderInteractor,
    CreateOrderInteractor,
)
from vse_po_99.domain.access import Role
from vse_po_99.domain.order import FulfillmentMethod
from vse_po_99.domain.restaurant import PaymentMethod
from vse_po_99.infrastructure.db.gateways.address import AddressDBGateway
from vse_po_99.infrastructure.db.gateways.cart import CartDBGateway
from vse_po_99.infrastructure.db.gateways.order import OrderDBGateway
from vse_po_99.infrastructure.db.gateways.product import ProductDBGateway
from vse_po_99.infrastructure.db.gateways.restaurant import RestaurantDBGateway
from vse_po_99.infrastructure.db.mappers.user import UserDBMapper
from vse_po_99.infrastructure.db.models.order import Order, OrderHistory
from vse_po_99.infrastructure.db.models.outbox import Outbox
from vse_po_99.infrastructure.db.models.product import Product, ProductComponent
from vse_po_99.infrastructure.db.models.user import User as UserRow

if TYPE_CHECKING:
    from collections.abc import Callable

    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    from vse_po_99.application.interfaces import (
        OrderGateway,
        OrderPublisher,
        TransactionManager,
    )
    from vse_po_99.domain.user import User


class CheckoutFactory(DataclassFactory[CreateOrderDto]):
    name = "Test customer"
    phone = "+70000000000"
    method = FulfillmentMethod.PICKUP
    address = None
    address_id = None
    kitchen_note = None
    courier_note = None
    payment = PaymentMethod.TERMINAL
    cash = None
    exact = False
    consent = True
    desired = None


class VersionFactory(DataclassFactory[OrderVersionDto]):
    id = Use(lambda: str(uuid4()))
    version = 1


class LocalMenuURLs:
    def public_url(self, key: str) -> str:
        return "https://media.example.org/" + key


@dataclass(frozen=True)
class OutboxReadback:
    """Observe the committed boundary without using an AMQP broker."""

    sessions: async_sessionmaker[AsyncSession]

    async def after_commit(self, oid: str) -> None:
        async with self.sessions() as observer:
            version = await observer.scalar(
                select(Order.version).where(Order.id == oid)
            )
            assert version is not None
            event = await observer.scalar(
                select(Outbox.id).where(Outbox.ticket == oid, Outbox.version == version)
            )
            assert event is not None


@dataclass(frozen=True)
class Shop:
    sessions: async_sessionmaker[AsyncSession]
    admin: User
    chef: User
    courier: User
    customer: User
    bundle: str
    pickup: str
    parts: tuple[str, str]

    def gateway(self, db: AsyncSession) -> OrderDBGateway:
        return OrderDBGateway(db, ProductDBGateway(db, LocalMenuURLs()))

    def cart(self, db: AsyncSession) -> CartDBGateway:
        return CartDBGateway(db, LocalMenuURLs())

    def checkout(self, db: AsyncSession) -> CreateOrderInteractor:
        return CreateOrderInteractor(
            self.gateway(db),
            RestaurantDBGateway(db, LocalMenuURLs()),
            self.cart(db),
            AddressDBGateway(db),
            db,
            OutboxReadback(self.sessions),
            uuid7,
        )

    def command[T](
        self,
        db: AsyncSession,
        interactor: Callable[[OrderGateway, TransactionManager, OrderPublisher], T],
    ) -> T:
        return interactor(self.gateway(db), db, OutboxReadback(self.sessions))

    async def checkout_cart(
        self,
        product: str,
        qty: int,
        dto: CreateOrderDto | None = None,
    ):
        async with self.sessions() as db:
            owner = await self.cart(db).merge(self.customer.id, None)
            await self.cart(db).set_item(owner, product, qty, False)
            await db.commit()
            return await self.checkout(db)(
                dto or CheckoutFactory.build(), uuid4().hex, self.customer
            )

    async def confirm(self, oid: str, version: int, tariff: str | None = None):
        async with self.sessions() as db:
            return await self.command(db, ConfirmOrderInteractor)(
                ConfirmOrderDto(
                    id=oid,
                    version=version,
                    agreed=True,
                    tariff=tariff,
                    custom_fee=None,
                    reason=None,
                    receive_at=None,
                ),
                self.chef,
            )

    async def events(self, oid: str):
        async with self.sessions() as db:
            history = (
                (
                    await db.execute(
                        select(OrderHistory.version, OrderHistory.action)
                        .where(OrderHistory.ticket == oid)
                        .order_by(OrderHistory.version)
                    )
                )
                .tuples()
                .all()
            )
            outbox = (
                (
                    await db.execute(
                        select(Outbox.version, Outbox.action)
                        .where(Outbox.ticket == oid)
                        .order_by(Outbox.version)
                    )
                )
                .tuples()
                .all()
            )
        return history, outbox


@pytest_asyncio.fixture
async def pg_shop(pg_sessions):
    users = [
        UserRow(
            id=str(uuid4()),
            email=f"{role.lower()}@example.org",
            first_name=role.title(),
            last_name="Test",
            password_hash=uuid4().hex,
            is_verified=True,
            role=role,
        )
        for role in (Role.ADMIN, Role.CHEF, Role.COURIER, Role.CUSTOMER)
    ]
    admin, chef, courier, customer = users
    async with pg_sessions() as db:
        db.add_all(users)
        await db.flush()
        products = [
            Product(
                id=str(uuid4()),
                owner_id=admin.id,
                name=name,
                slug=slug,
                price=Decimal(price),
                kind=kind,
                photo_key=f"{slug}.webp",
                published_at=datetime.now(UTC),
            )
            for name, slug, price, kind in (
                ("Сет", "bundle", "350.25", "BUNDLE"),
                ("Самовывоз", "pickup", "99.50", "SIMPLE"),
                ("Первая порция", "part-a", "100.00", "SIMPLE"),
                ("Вторая порция", "part-b", "50.00", "SIMPLE"),
            )
        ]
        bundle, pickup, a, b = products
        db.add_all(products)
        await db.flush()
        db.add_all(
            [
                ProductComponent(
                    bundle=bundle.id, component=a.id, position=0, quantity=2
                ),
                ProductComponent(
                    bundle=bundle.id, component=b.id, position=1, quantity=1
                ),
            ]
        )
        await db.commit()
    mapper = UserDBMapper()
    return Shop(
        sessions=pg_sessions,
        admin=mapper.to_domain(admin),
        chef=mapper.to_domain(chef),
        courier=mapper.to_domain(courier),
        customer=mapper.to_domain(customer),
        bundle=bundle.id,
        pickup=pickup.id,
        parts=(a.id, b.id),
    )


def delivery_address() -> AddressDto:
    return AddressDto(city="Тюмень", street="Тестовая", house="7")
