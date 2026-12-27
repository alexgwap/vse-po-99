from datetime import datetime  # noqa: TC003 - SQLAlchemy reads this annotation

from sqlalchemy import DateTime, FetchedValue, Uuid, func
from sqlalchemy.orm import (  # noqa: TC002 - SQLAlchemy reads this annotation
    Mapped,
    mapped_column,
)


class UuidPrimaryKeyMixin:
    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, sort_order=-1
    )


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UpdatedAtMixin:
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        server_onupdate=FetchedValue(),
    )
