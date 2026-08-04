"""Single import surface for Alembic's autogenerate.

`env.py` imports only this module. Every model class must be re-exported here
(`... as ...`) so that importing it populates ``Base.metadata`` with every
table. The explicit re-export keeps "remove unused import" lint passes from
silently emptying the metadata, which would make autogenerate produce empty
migrations.
"""

from fastapi_email_password.infrastructure.db.models.base import Base as Base
from fastapi_email_password.infrastructure.db.models.product import Product as Product
from fastapi_email_password.infrastructure.db.models.user import User as User
