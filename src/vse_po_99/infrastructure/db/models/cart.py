from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
)
from sqlalchemy.orm import Mapped, mapped_column

from vse_po_99.domain.cart import MAX_CART_QUANTITY
from vse_po_99.infrastructure.db.models.base import Base
from vse_po_99.infrastructure.db.models.mixins import CreatedAtMixin, UpdatedAtMixin


class CartItem(CreatedAtMixin, UpdatedAtMixin, Base):
    __tablename__ = "basket"
    owner: Mapped[str] = mapped_column(primary_key=True)
    product: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    favorite: Mapped[bool] = mapped_column(primary_key=True)
    quantity: Mapped[int]
    __table_args__ = (
        CheckConstraint(f"quantity between 1 and {MAX_CART_QUANTITY}", name="quantity"),
    )
