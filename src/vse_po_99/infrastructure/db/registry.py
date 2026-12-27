"""Single import surface for Alembic's autogenerate.

`env.py` imports only this module. Every model class must be re-exported here
(`... as ...`) so that importing it populates ``Base.metadata`` with every
table. The explicit re-export keeps "remove unused import" lint passes from
silently emptying the metadata, which would make autogenerate produce empty
migrations.
"""

from vse_po_99.infrastructure.db.models.address import Address as Address
from vse_po_99.infrastructure.db.models.audit import (
    AuditEntry as AuditEntry,
)
from vse_po_99.infrastructure.db.models.base import Base as Base
from vse_po_99.infrastructure.db.models.cart import CartItem as CartItem
from vse_po_99.infrastructure.db.models.order import Order as Order
from vse_po_99.infrastructure.db.models.order import (
    OrderHistory as OrderHistory,
)
from vse_po_99.infrastructure.db.models.order import OrderItem as OrderItem
from vse_po_99.infrastructure.db.models.outbox import Outbox as Outbox
from vse_po_99.infrastructure.db.models.product import Product as Product
from vse_po_99.infrastructure.db.models.product import (
    ProductComponent as ProductComponent,
)
from vse_po_99.infrastructure.db.models.restaurant import (
    Content as Content,
)
from vse_po_99.infrastructure.db.models.restaurant import (
    Restaurant as Restaurant,
)
from vse_po_99.infrastructure.db.models.restaurant import (
    SectionProduct as SectionProduct,
)
from vse_po_99.infrastructure.db.models.user import User as User
