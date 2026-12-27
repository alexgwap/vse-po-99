from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from vse_po_99.infrastructure.db.models.base import Base
from vse_po_99.infrastructure.db.models.mixins import (
    UpdatedAtMixin,
    UuidPrimaryKeyMixin,
)


class Order(UuidPrimaryKeyMixin, UpdatedAtMixin, Base):
    __tablename__ = "orders"
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012
    number: Mapped[int] = mapped_column(Identity(start=1001), unique=True)
    customer: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest: Mapped[str | None] = mapped_column(index=True)
    source: Mapped[str]
    request_key: Mapped[str] = mapped_column(unique=True)
    fingerprint: Mapped[str]
    name: Mapped[str]
    phone: Mapped[str] = mapped_column(index=True)
    address: Mapped[dict | None] = mapped_column(JSONB)
    kitchen_note: Mapped[str | None]
    courier_note: Mapped[str | None]
    desired: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    preorder: Mapped[bool]
    conditions: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(index=True)
    method: Mapped[str]
    subtotal: Mapped[Decimal] = mapped_column(Numeric(21, 2))
    fee: Mapped[Decimal | None] = mapped_column(Numeric(21, 2))
    payment: Mapped[str]
    actual: Mapped[str | None]
    cash: Mapped[Decimal | None] = mapped_column(Numeric(21, 2))
    operator: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    courier: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    version: Mapped[int]
    attempts: Mapped[int]
    created: Mapped[datetime] = mapped_column(
        "created_at", DateTime(timezone=True), index=True, server_default=func.now()
    )
    confirmed: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cooking: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ready: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    delivering: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
    cancelled: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint(
            "subtotal>0 and (fee is null or fee>=0) and (method='delivery' "
            "or (method='pickup' and fee=0))",
            name="totals",
        ),
        CheckConstraint(
            "status in "
            "('pending','confirmed','cooking','ready','delivering',"
            "'completed','cancelled') "
            "and (status!='completed' or (actual is not null and completed "
            "is not null and fee is not null))",
            name="status",
        ),
        Index("ix_orders_updated_at_id", "updated_at", "id"),
    )


class OrderItem(Base):
    __tablename__ = "order_items"
    ticket: Mapped[str] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    product: Mapped[str] = mapped_column(
        ForeignKey("products.id"), primary_key=True, index=True
    )
    name: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(21, 2))
    quantity: Mapped[int]
    parts: Mapped[list] = mapped_column(JSONB)
    __table_args__ = (CheckConstraint("quantity>0 and price>0", name="line"),)


class OrderHistory(Base):
    __tablename__ = "history"
    ticket: Mapped[str] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    version: Mapped[int] = mapped_column(primary_key=True)
    author: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    author_role: Mapped[str | None]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    action: Mapped[str]
    details: Mapped[dict] = mapped_column(JSONB)
    __table_args__ = (
        Index(
            "uq_history_payment_event",
            "ticket",
            unique=True,
            postgresql_where=text("action IN ('complete', 'issue')"),
        ),
    )
