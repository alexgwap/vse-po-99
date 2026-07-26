from sqlalchemy import false
from sqlalchemy.orm import Mapped, mapped_column

from fastapi_email_password.db.models.base import Base


class User(Base):
    id: Mapped[int] = mapped_column(primary_key=True, auto_increment=True)
    email: Mapped[str] = mapped_column(unique=True, index=True)
    is_verified: Mapped[bool] = mapped_column(default=False, server_default=false())
    password_hash: Mapped[str]
