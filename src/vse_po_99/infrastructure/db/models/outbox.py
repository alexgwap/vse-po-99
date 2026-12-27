from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from vse_po_99.infrastructure.db.models.base import Base
from vse_po_99.infrastructure.db.models.mixins import (
    CreatedAtMixin,
    UuidPrimaryKeyMixin,
)


class Outbox(UuidPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "outbox"
    ticket: Mapped[str] = mapped_column(ForeignKey("orders.id"))
    version: Mapped[int]
    action: Mapped[str]
    sent: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), sort_order=1)
    __table_args__ = (Index("unsent", "id", postgresql_where=text("sent IS NULL")),)
