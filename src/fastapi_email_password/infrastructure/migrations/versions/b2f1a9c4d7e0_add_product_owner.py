"""add product owner

Revision ID: b2f1a9c4d7e0
Revises: 1ba8c25d5e06
Create Date: 2026-07-31 00:00:00.000000+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b2f1a9c4d7e0"
down_revision: str | None = "1ba8c25d5e06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "products",
        sa.Column("owner_id", sa.Uuid(as_uuid=False), nullable=False),
    )
    op.create_index(
        op.f("ix_products_owner_id"), "products", ["owner_id"], unique=False
    )
    op.create_foreign_key(
        op.f("fk_products_owner_id_users"),
        "products",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        op.f("fk_products_owner_id_users"), "products", type_="foreignkey"
    )
    op.drop_index(op.f("ix_products_owner_id"), table_name="products")
    op.drop_column("products", "owner_id")
