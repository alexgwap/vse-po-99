from functools import partial

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import relationship as sqlalchemy_relationship

# Use this factory for model relationships and load them explicitly in queries.
relationship = partial(sqlalchemy_relationship, lazy="raise")

# Deterministic constraint/index names so Alembic autogenerate emits stable,
# reversible DDL. `ix` uses `column_0_label` (table-qualified) rather than
# `column_0_name` to keep index names unique across tables in one schema.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(AsyncAttrs, DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
