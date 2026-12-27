from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, String, false
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from vse_po_99.infrastructure.db.models.base import Base
from vse_po_99.infrastructure.db.models.mixins import (
    CreatedAtMixin,
    UpdatedAtMixin,
    UuidPrimaryKeyMixin,
)


class User(UuidPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin, Base):
    __tablename__ = "users"
    __mapper_args__ = {"eager_defaults": True}  # noqa: RUF012

    email: Mapped[str] = mapped_column(unique=True, index=True)
    first_name: Mapped[str]
    last_name: Mapped[str]
    is_verified: Mapped[bool] = mapped_column(default=False, server_default=false())
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(server_default="CUSTOMER")
    access_version: Mapped[int] = mapped_column(BigInteger, server_default="0")
    retained_session_id: Mapped[str | None] = mapped_column(String(64))
    blocked: Mapped[bool] = mapped_column(server_default=false())
    phone: Mapped[str | None]
    preferences: Mapped[dict | None] = mapped_column(JSONB)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint(
            "role in ('CUSTOMER','OPERATOR','COURIER','CHEF','ADMIN')",
            name="valid_role",
        ),
    )
