from sqlalchemy import ForeignKey, Uuid, true
from sqlalchemy.orm import Mapped, mapped_column

from fastapi_email_password.infrastructure.db.models.base import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    owner_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )
    name: Mapped[str]
    price: Mapped[int]
    description: Mapped[str | None] = mapped_column(default=None)
    photo_key: Mapped[str | None] = mapped_column(default=None)
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())
