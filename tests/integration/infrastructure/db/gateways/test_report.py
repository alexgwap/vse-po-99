from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from tests.support.orders import CheckoutFactory, VersionFactory, delivery_address
from vse_po_99.application.dto.order import CompleteOrderDto
from vse_po_99.application.dto.report import OrderQueueDto, ReportPeriodDto
from vse_po_99.application.interactors.order import (
    ClaimOrderInteractor,
    CompleteDeliveryInteractor,
    DispatchOrderInteractor,
    IssuePickupInteractor,
    MarkOrderReadyInteractor,
    StartCookingInteractor,
)
from vse_po_99.domain.access import Role
from vse_po_99.domain.order import FulfillmentMethod
from vse_po_99.domain.restaurant import TYUMEN, PaymentMethod
from vse_po_99.infrastructure.db.gateways.report import ReportDBGateway
from vse_po_99.infrastructure.db.models.order import Order
from vse_po_99.infrastructure.db.models.user import User

pytestmark = [pytest.mark.integration, pytest.mark.postgres, pytest.mark.asyncio]


async def ready_order(shop, order, *, tariff=None):
    async with shop.sessions() as db:
        claimed = await shop.command(db, ClaimOrderInteractor)(
            VersionFactory.build(id=order.id, version=order.version), shop.chef
        )
    confirmed = await shop.confirm(order.id, claimed.version, tariff=tariff)
    async with shop.sessions() as db:
        cooking = await shop.command(db, StartCookingInteractor)(
            VersionFactory.build(id=order.id, version=confirmed.version), shop.chef
        )
        return await shop.command(db, MarkOrderReadyInteractor)(
            VersionFactory.build(id=order.id, version=cooking.version), shop.chef
        )


async def test_report_reconciles_exact_cents_and_historical_payment_author(pg_shop):
    delivery = await pg_shop.checkout_cart(
        pg_shop.bundle,
        2,
        CheckoutFactory.build(
            method=FulfillmentMethod.DELIVERY,
            address=delivery_address(),
            payment=PaymentMethod.CASH,
            cash=Decimal("1000.00"),
        ),
    )
    pickup = await pg_shop.checkout_cart(pg_shop.pickup, 1)
    assert delivery.subtotal == Decimal("700.50")
    assert delivery.total is None
    assert pickup.total == Decimal("99.50")

    ready = await ready_order(pg_shop, delivery, tariff="8")
    assert ready.total == Decimal("900.50")
    async with pg_shop.sessions() as db:
        kitchen = await ReportDBGateway(db).queue(
            pg_shop.chef, "kitchen", OrderQueueDto(number=delivery.number)
        )
        parts = kitchen.items[0]["items"][0]["parts"]
        assert [(part["id"], part["quantity"]) for part in parts] == list(
            zip(pg_shop.parts, (4, 2), strict=True)
        )
        dispatched = await pg_shop.command(db, DispatchOrderInteractor)(
            VersionFactory.build(id=delivery.id, version=ready.version), pg_shop.courier
        )
        queue = await ReportDBGateway(db).queue(
            pg_shop.courier, "delivery", OrderQueueDto(group="mine")
        )
        assert queue.expected_cash == Decimal("900.50")
        assert queue.items[0]["change"] == Decimal("99.50")
        finished = await pg_shop.command(db, CompleteDeliveryInteractor)(
            CompleteOrderDto(
                id=delivery.id,
                version=dispatched.version,
                paid=True,
                actual=PaymentMethod.TERMINAL,
            ),
            pg_shop.admin,
        )
        assert finished.payment == "cash"
        assert finished.actual == "terminal"

    ready_pickup = await ready_order(pg_shop, pickup)
    async with pg_shop.sessions() as db:
        await pg_shop.command(db, IssuePickupInteractor)(
            CompleteOrderDto(
                id=pickup.id,
                version=ready_pickup.version,
                paid=True,
                actual=PaymentMethod.TRANSFER,
            ),
            pg_shop.chef,
        )
        await db.execute(
            update(User).where(User.id == pg_shop.admin.id).values(role=Role.CUSTOMER)
        )
        await db.commit()

    async with pg_shop.sessions() as db:
        completed = (
            await db.scalars(
                select(Order.completed).where(Order.id.in_([pickup.id, delivery.id]))
            )
        ).all()
        dates = [value.astimezone(TYUMEN).date() for value in completed]
        reader = ReportDBGateway(db)
        report = await reader.report(ReportPeriodDto(start=min(dates), end=max(dates)))
        assert (report.orders, report.revenue, report.average) == (
            2,
            Decimal("1000.00"),
            Decimal("500.00"),
        )
        products = {
            row["product"]: (row["units"], Decimal(row["revenue"]))
            for row in report.products
        }
        assert products == {
            pg_shop.bundle: (2, Decimal("700.50")),
            pg_shop.pickup: (1, Decimal("99.50")),
        }
        assert report.repeat_customers == 1
        assert report.courier_cash == []
        assert {
            (row["author"], row["author_role"], row["actual"], Decimal(row["revenue"]))
            for row in report.payments_by_staff
        } == {
            (pg_shop.admin.id, "ADMIN", "terminal", Decimal("900.50")),
            (pg_shop.chef.id, "CHEF", "transfer", Decimal("99.50")),
        }
        assert not report.current


async def test_report_period_starts_at_tyumen_midnight_and_excludes_next_day(pg_shop):
    start = datetime(2026, 12, 21, tzinfo=TYUMEN)
    end = start + timedelta(days=1)
    orders = []
    for _ in range(3):
        pickup = await pg_shop.checkout_cart(pg_shop.pickup, 1)
        ready = await ready_order(pg_shop, pickup)
        async with pg_shop.sessions() as db:
            completed = await pg_shop.command(db, IssuePickupInteractor)(
                CompleteOrderDto(
                    id=pickup.id,
                    version=ready.version,
                    paid=True,
                    actual=PaymentMethod.TERMINAL,
                ),
                pg_shop.chef,
            )
        orders.append(completed.id)

    async with pg_shop.sessions() as db:
        stamps = (start - timedelta(microseconds=1), start, end)
        for oid, stamp in zip(orders, stamps, strict=True):
            await db.execute(
                update(Order).where(Order.id == oid).values(completed=stamp)
            )
        await db.commit()

    async with pg_shop.sessions() as db:
        reader = ReportDBGateway(db)
        report = await reader.report(
            ReportPeriodDto(start=start.date(), end=start.date())
        )
        assert report.start == start
        assert report.end_exclusive == end
        assert (report.orders, report.revenue, report.average) == (
            1,
            Decimal("99.50"),
            Decimal("99.50"),
        )
        assert report.products[0]["units"] == 1
        empty_day = end.date() + timedelta(days=1)
        empty = await reader.report(ReportPeriodDto(start=empty_day, end=empty_day))
        assert (empty.orders, empty.revenue, empty.average) == (
            0,
            Decimal(0),
            Decimal(0),
        )
        assert empty.products == []
        assert empty.payment == []
        assert empty.payments_by_staff == []
        assert empty.cooking is None
