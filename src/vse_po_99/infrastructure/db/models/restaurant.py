from datetime import datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from vse_po_99.infrastructure.db.models.base import Base
from vse_po_99.infrastructure.db.models.mixins import (
    CreatedAtMixin,
    UpdatedAtMixin,
    UuidPrimaryKeyMixin,
)


class Restaurant(CreatedAtMixin, UpdatedAtMixin, Base):
    __tablename__ = "restaurant"
    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[dict] = mapped_column(JSONB)


class Content(UuidPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, Base):
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012
    __tablename__ = "content"
    kind: Mapped[str]
    title: Mapped[str]
    slug: Mapped[str] = mapped_column(unique=True)
    body: Mapped[str | None]
    target: Mapped[str | None]
    photo_key: Mapped[str | None]
    position: Mapped[int]
    upsell: Mapped[bool]
    enabled: Mapped[bool]
    starts: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SectionProduct(Base):
    __tablename__ = "membership"
    section: Mapped[str] = mapped_column(ForeignKey("content.id"), primary_key=True)
    product: Mapped[str] = mapped_column(
        ForeignKey("products.id"), primary_key=True, index=True
    )
    position: Mapped[int]
