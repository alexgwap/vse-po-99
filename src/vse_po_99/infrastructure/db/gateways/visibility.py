from sqlalchemy import func, or_

from vse_po_99.infrastructure.db.models.product import (
    Product,
)
from vse_po_99.infrastructure.db.models.restaurant import (
    Content,
)


def visible():
    return Product.published_at.is_not(None) & ~Product.archived & Product.standalone


def live():
    return (
        Content.enabled
        & or_(Content.starts.is_(None), Content.starts <= func.now())
        & or_(Content.ends.is_(None), Content.ends > func.now())
    )
