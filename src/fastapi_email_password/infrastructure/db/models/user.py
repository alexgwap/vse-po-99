from sqlalchemy import Uuid, false
from sqlalchemy.orm import Mapped, mapped_column

from fastapi_email_password.infrastructure.db.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    first_name: Mapped[str]
    last_name: Mapped[str]
    is_verified: Mapped[bool] = mapped_column(default=False, server_default=false())
    photo_key: Mapped[str | None] = mapped_column(default=None)
    password_hash: Mapped[str]
