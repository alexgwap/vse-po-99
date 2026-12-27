from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    Uuid,
    false,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from vse_po_99.infrastructure.db.models.base import Base
from vse_po_99.infrastructure.db.models.mixins import (
    CreatedAtMixin,
    UpdatedAtMixin,
    UuidPrimaryKeyMixin,
)


class Product(UuidPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, Base):
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012
    __tablename__ = "products"

    owner_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    name: Mapped[str]
    price: Mapped[Decimal] = mapped_column(Numeric(21, 2))
    description: Mapped[str | None] = mapped_column(default=None)
    photo_key: Mapped[str | None] = mapped_column(default=None)
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())
    slug: Mapped[str | None] = mapped_column(unique=True)
    kind: Mapped[str] = mapped_column(server_default="SIMPLE")
    ingredients: Mapped[str | None]
    old_price: Mapped[Decimal | None] = mapped_column(Numeric(21, 2))
    weight_g: Mapped[int | None]
    pieces: Mapped[int | None]
    kcal_per_100g: Mapped[int | None]
    spicy: Mapped[bool] = mapped_column(server_default=false())
    standalone: Mapped[bool] = mapped_column(server_default=true())
    new: Mapped[bool] = mapped_column(server_default=false())
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived: Mapped[bool] = mapped_column(server_default=false())
    __table_args__ = (
        CheckConstraint("kind IN ('SIMPLE','BUNDLE')", name="product_kind"),
        Index(
            "ix_products_search_trgm",
            "name",
            "description",
            "ingredients",
            postgresql_using="gin",
            postgresql_ops={
                "name": "gin_trgm_ops",
                "description": "gin_trgm_ops",
                "ingredients": "gin_trgm_ops",
            },
        ),
        Index(
            "catalog_price",
            "price",
            "id",
            postgresql_where=text(
                "published_at IS NOT NULL AND standalone AND NOT archived"
            ),
        ),
        Index("ix_products_created_at_id", "created_at", "id"),
        Index("ix_products_updated_at_id", "updated_at", "id"),
        CheckConstraint(
            "published_at IS NULL OR (photo_key IS NOT NULL AND price>0 AND "
            "slug IS NOT NULL)",
            name="publication",
        ),
    )


class ProductComponent(Base):
    __tablename__ = "parts"
    bundle: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    component: Mapped[str] = mapped_column(
        ForeignKey("products.id"), primary_key=True, index=True
    )
    quantity: Mapped[int]
    position: Mapped[int]
    __table_args__ = (
        CheckConstraint("bundle<>component AND quantity>0", name="positive"),
    )
