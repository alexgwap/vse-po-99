from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import TYPE_CHECKING
from urllib.parse import urlencode

from sqlalchemy import Text, cast, func, or_, select, true, tuple_
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.report import (
    AuditEntryDto,
    OrderQueuePageDto,
    ReportPeriodDto,
    SalesReportDto,
)
from vse_po_99.application.interfaces import (
    ReportGateway,
)
from vse_po_99.domain.errors import RuleCode, require
from vse_po_99.domain.order import (
    FulfillmentMethod,
    OrderStatus,
    available_actions,
)
from vse_po_99.domain.restaurant import TYUMEN
from vse_po_99.infrastructure.db.mappers.common import fields
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.order import (
    Order,
    OrderHistory,
    OrderItem,
)

if TYPE_CHECKING:
    from typing import Any

    from vse_po_99.application.dto.report import (
        OrderQueueDto,
    )
    from vse_po_99.domain.user import User


def period(filters: ReportPeriodDto | None = None):
    filters = filters or ReportPeriodDto()
    today = datetime.now(TYUMEN).date()
    start = datetime.combine(filters.start or today, time.min, TYUMEN)
    end = datetime.combine(filters.end or today, time.min, TYUMEN) + timedelta(days=1)
    require(start < end, RuleCode.INVALID_PERIOD)
    return start, end


def within(col, start, end):
    return (col >= start) & (col < end)


class ReportDBGateway(ReportGateway):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def mappings(self, stmt):
        return [dict(r) for r in (await self._session.execute(stmt)).mappings()]

    async def audit(self, offset: int) -> list[AuditEntryDto]:
        return [
            AuditEntryDto(**fields(a))
            for a in await self._session.scalars(
                select(AuditEntry)
                .order_by(AuditEntry.id.desc())
                .offset(offset)
                .limit(100)
            )
        ]

    def groups(self, user: User | None, start: datetime, end: datetime):
        status = Order.status
        open_order = status.not_in(["cancelled", "completed"])
        conditions = {
            "new": (status == "pending")
            & Order.operator.is_(None)
            & (Order.attempts == 0),
            "claimed": (status == "pending") & Order.operator.is_not(None),
            "missed": (status == "pending")
            & (Order.attempts > 0)
            & Order.operator.is_(None),
            "preorders": Order.preorder & open_order,
            "pickup": (Order.method == "pickup") & open_order,
            "waiting": (status == "confirmed") & ~Order.preorder,
            "active": open_order,
            "history": ~open_order,
            "today": within(Order.completed, start, end),
        }

        if user is not None:
            conditions["mine"] = (Order.courier == user.id) & (status == "delivering")
        return conditions

    def _counts_query(self, user: User | None = None):
        groups = self.groups(user, *period())
        for key in ("pending", "confirmed", "cooking", "ready", "delivering"):
            groups[key] = Order.status == key
        groups["ready_pickup"] = groups["ready"] & (Order.method == "pickup")
        groups["ready_delivery"] = groups["ready"] & (Order.method == "delivery")
        return select(
            *(
                func.count().filter(condition).label(key)
                for key, condition in groups.items()
            )
        )

    async def counts(self, user: User) -> dict:
        return (await self.mappings(self._counts_query(user)))[0]

    async def counts_snapshot(self) -> tuple[dict[str, int], dict[str, int]]:
        per_courier = (
            select(Order.courier, func.count().label("count"))
            .where(Order.status == "delivering", Order.courier.is_not(None))
            .group_by(Order.courier)
            .subquery()
        )
        snapshot = (
            await self.mappings(
                self._counts_query().add_columns(
                    select(
                        func.jsonb_object_agg(
                            per_courier.c.courier, per_courier.c.count
                        )
                    )
                    .scalar_subquery()
                    .label("per_courier")
                )
            )
        )[0]
        couriers = snapshot.pop("per_courier") or {}
        return snapshot, couriers

    async def queue(
        self, user: User, screen: str, filters: OrderQueueDto
    ) -> OrderQueuePageDto:
        start, end = period()
        status = Order.status
        groups_by_name = self.groups(user, start, end)
        where = []
        if screen == "customer":
            where.append(Order.customer == user.id)
        if screen == "kitchen":
            where.append(status.in_(["confirmed", "cooking", "ready"]))
        if screen == "delivery":
            where.extend(
                [
                    Order.method == "delivery",
                    or_(
                        status.in_(["ready", "delivering"]),
                        within(Order.completed, start, end),
                    ),
                ]
            )
        for k in ("phone", "number", "method", "source", "actual", "status"):
            if (value := getattr(filters, k)) is not None:
                where.append(getattr(Order, k) == value)
        if filters.start or filters.end:
            where.append(within(getattr(Order, filters.date_by), *period(filters)))
        count = func.count()
        group_filter = groups_by_name[filters.group] if filters.group else None
        group_count = count.filter(group_filter) if group_filter is not None else count
        status_counts = (
            select(
                status.label("status"), count.label("count"), group_count.label("total")
            )
            .where(*where)
            .group_by(status)
            .subquery()
        )
        if group_filter is not None:
            where.append(group_filter)
        metadata = select(
            func.jsonb_object_agg(status_counts.c.status, status_counts.c.count).label(
                "counts"
            ),
            func.coalesce(func.sum(status_counts.c.total), 0).label("total"),
        ).subquery()
        sort = filters.sort or (
            "recent"
            if screen == "customer"
            else "due"
            if screen == "kitchen"
            else "oldest"
        )

        def ordering(columns):
            primary = {
                "recent": columns.created.desc(),
                "updated": columns.updated_at.desc(),
                "due": columns.desired.asc().nulls_first(),
                "oldest": columns.created.asc(),
                "number": columns.number.asc(),
            }[sort]
            if sort == "updated":
                return primary, columns.id.desc()
            return primary, columns.created, columns.id

        keys = "id number status desired method version created updated_at preorder"
        if screen != "customer":
            keys += " operator courier"
        if screen == "kitchen":
            keys += " kitchen_note"
        if screen in ("delivery", "operator"):
            keys += " phone address name payment cash subtotal fee courier_note"
        if screen == "operator":
            keys += " attempts source kitchen_note actual"
        cols = [getattr(Order, k).label(k) for k in keys.split()]
        page = (
            select(*cols)
            .where(*where)
            .order_by(*ordering(Order))
            .offset(filters.offset)
            .limit(filters.limit)
            .subquery()
        )
        source = metadata.outerjoin(page, true())
        extra: list[Any] = []
        if screen == "delivery":
            amount = Order.subtotal + Order.fee
            expected = (Order.payment == "cash") & (status == "delivering")
            received = (Order.actual == "cash") & within(Order.completed, start, end)
            cash = (
                select(
                    func.coalesce(func.sum(amount).filter(expected), 0).label(
                        "expected_cash"
                    ),
                    func.coalesce(func.sum(amount).filter(received), 0).label(
                        "received_cash"
                    ),
                )
                .where(Order.courier == user.id, or_(expected, received))
                .subquery()
            )
            source = source.join(cash, true())
            extra.extend((cash.c.expected_cash, cash.c.received_cash))
        if screen == "kitchen":
            items = (
                select(
                    func.jsonb_agg(
                        aggregate_order_by(
                            func.jsonb_build_object(
                                "name",
                                OrderItem.name,
                                "quantity",
                                OrderItem.quantity,
                                "parts",
                                OrderItem.parts,
                            ),
                            OrderItem.product,
                        )
                    )
                )
                .where(OrderItem.ticket == page.c.id)
                .correlate(page)
            )
            extra.append(items.scalar_subquery().label("items"))

        results = await self.mappings(
            select(page, metadata, *extra)
            .select_from(source)
            .order_by(*ordering(page.c))
        )
        summary = results[0]
        counts_by_status = summary["counts"] or {}
        total = int(summary["total"])
        expected_cash = summary.get("expected_cash")
        received_cash = summary.get("received_cash")
        rows = []
        for row in results:
            if row["id"] is not None:
                rows.append(
                    {
                        key: value
                        for key, value in row.items()
                        if key
                        not in {"counts", "total", "expected_cash", "received_cash"}
                    }
                )
        if screen != "customer":
            author_id = user.id
            role = user.role
            for row in rows:
                row["actions"] = available_actions(
                    FulfillmentMethod(row["method"]),
                    OrderStatus(row["status"]),
                    row["operator"],
                    row["courier"],
                    author_id,
                    role,
                )
        if screen == "kitchen":
            for row in rows:
                row["items"] = row["items"] or []
                for item in row["items"]:
                    for part in item["parts"]:
                        part["quantity"] *= item["quantity"]
        if screen in ("delivery", "operator"):
            for row in rows:
                row["total"] = (
                    row["subtotal"] + row["fee"] if row["fee"] is not None else None
                )
                if row["cash"] and row["total"]:
                    row["change"] = row["cash"] - row["total"]
                if row["address"]:
                    addr = row["address"]
                    row["route"] = "https://yandex.ru/maps/?" + urlencode(
                        {
                            "rtext": "~"
                            + ", ".join(addr[k] for k in ("city", "street", "house"))
                        }
                    )
        return OrderQueuePageDto(
            items=rows,
            counts=counts_by_status,
            total=total or 0,
            expected_cash=expected_cash,
            received_cash=received_cash,
        )

    async def report(self, filters: ReportPeriodDto) -> SalesReportDto:
        start, end = period(filters)
        completed = (
            select(
                Order.id,
                Order.customer,
                Order.source,
                Order.method,
                Order.actual,
                Order.operator,
                Order.courier,
                Order.completed,
                Order.created.label("created"),
                Order.confirmed,
                Order.ready,
                Order.cooking,
                Order.delivering,
                (Order.subtotal + Order.fee).label("amount"),
            )
            .where(within(Order.completed, start, end))
            .cte("completed_orders")
        )
        sales = completed.c
        amount = sales.amount
        totals = select(
            func.count().label("orders"),
            func.coalesce(func.sum(amount), 0).label("revenue"),
            func.round(func.coalesce(func.avg(amount), 0), 2).label("average"),
            func.avg(func.extract("epoch", sales.confirmed - sales.created)).label(
                "confirmation"
            ),
            func.avg(func.extract("epoch", sales.ready - sales.cooking)).label(
                "cooking"
            ),
            func.avg(func.extract("epoch", sales.completed - sales.delivering)).label(
                "delivery"
            ),
        ).subquery()

        def records(statement, *, order=None):
            rows = statement.subquery()
            value = func.to_jsonb(rows.table_valued())
            if order is not None:
                value = aggregate_order_by(value, *order(rows.c))
            return select(func.jsonb_agg(value)).scalar_subquery()

        current = (
            select(Order.status, func.count().label("count"))
            .where(Order.status.not_in(["cancelled", "completed"]))
            .group_by(Order.status)
            .subquery()
        )
        local = func.timezone(TYUMEN.key, sales.completed)
        dimensions = {
            "source": sales.source,
            "method": sales.method,
            "payment": sales.actual,
            "hour": func.date_trunc("hour", local),
            "day": func.date_trunc("day", local),
            "operator": sales.operator,
        }
        # GROUPING distinguishes actual NULL values from columns omitted by a set.
        grouped = (
            select(
                *(column.label(key) for key, column in dimensions.items()),
                *(
                    func.grouping(column).label(f"omitted_{key}")
                    for key, column in dimensions.items()
                ),
                func.count().label("orders"),
                cast(func.sum(amount), Text).label("revenue"),
            )
            .group_by(func.grouping_sets(*(tuple_(col) for col in dimensions.values())))
            .cte("sales_breakdowns")
        )
        breakdowns = {
            key: records(
                select(
                    grouped.c[key].label("group"),
                    grouped.c.orders,
                    grouped.c.revenue,
                ).where(grouped.c[f"omitted_{key}"] == 0),
                order=lambda columns: (columns.group,),
            )
            for key in dimensions
        }
        first_claim = (
            select(func.min(OrderHistory.at))
            .where(OrderHistory.ticket == Order.id, OrderHistory.action == "claim")
            .correlate(Order)
            .scalar_subquery()
        )
        call_wait = select(
            func.avg(func.extract("epoch", first_claim - Order.created))
        ).where(within(Order.created, start, end), Order.source == "site")
        arrival = func.date_trunc("hour", func.timezone(TYUMEN.key, Order.created))
        repeat_customers = select(func.count()).select_from(
            select(sales.customer)
            .where(sales.customer.is_not(None))
            .group_by(sales.customer)
            .having(func.count() > 1)
            .subquery()
        )
        history_period = within(OrderHistory.at, start, end)
        reason = OrderHistory.details["reason"].astext
        breakdowns.update(
            load=records(
                select(arrival.label("hour"), func.count().label("orders"))
                .where(within(Order.created, start, end))
                .group_by(arrival),
                order=lambda columns: (columns.hour,),
            ),
            products=records(
                select(
                    OrderItem.product,
                    func.max(OrderItem.name).label("name"),
                    func.sum(OrderItem.quantity).label("units"),
                    cast(func.sum(OrderItem.price * OrderItem.quantity), Text).label(
                        "revenue"
                    ),
                )
                .join(completed, sales.id == OrderItem.ticket)
                .group_by(OrderItem.product),
                order=lambda columns: (columns.units.desc(), columns.product),
            ),
            courier_cash=records(
                select(sales.courier, cast(func.sum(amount), Text).label("cash"))
                .where(sales.actual == "cash", sales.courier.is_not(None))
                .group_by(sales.courier)
            ),
            payments_by_staff=records(
                select(
                    OrderHistory.author,
                    OrderHistory.author_role,
                    sales.actual,
                    func.count().label("orders"),
                    cast(func.sum(amount), Text).label("revenue"),
                )
                .join(completed, sales.id == OrderHistory.ticket)
                .where(
                    OrderHistory.action.in_(("complete", "issue")),
                    OrderHistory.author.is_not(None),
                )
                .group_by(OrderHistory.author, OrderHistory.author_role, sales.actual)
            ),
            staff=records(
                select(
                    OrderHistory.author,
                    OrderHistory.author_role,
                    OrderHistory.action,
                    func.count().label("actions"),
                )
                .where(
                    OrderHistory.author.is_not(None),
                    history_period,
                    OrderHistory.action != "created",
                )
                .group_by(
                    OrderHistory.author, OrderHistory.author_role, OrderHistory.action
                )
            ),
            cancelled=records(
                select(reason.label("reason"), func.count().label("orders"))
                .where(OrderHistory.action == "cancel", history_period)
                .group_by(reason)
            ),
        )
        row = (
            (
                await self._session.execute(
                    select(
                        totals,
                        func.statement_timestamp().label("as_of"),
                        select(func.jsonb_object_agg(current.c.status, current.c.count))
                        .scalar_subquery()
                        .label("current"),
                        repeat_customers.scalar_subquery().label("repeat_customers"),
                        call_wait.scalar_subquery().label("call_wait"),
                        *(value.label(key) for key, value in breakdowns.items()),
                    )
                )
            )
            .mappings()
            .one()
        )
        result = dict(row)
        for key in breakdowns:
            result[key] = result[key] or []
        result["current"] = result["current"] or {}
        result["as_of"] = result["as_of"].astimezone(TYUMEN)
        return SalesReportDto(
            **result,
            start=start,
            end_exclusive=end,
            currency="RUB",
            duration_unit="seconds",
            filters={
                "date_by": "completed",
                "start": start.date(),
                "end": (end - timedelta(days=1)).date(),
            },
        )
