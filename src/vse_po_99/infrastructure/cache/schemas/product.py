from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from vse_po_99.domain.product import ProductComponent, ProductKind


class ProductCacheSchema(BaseModel):
    id: str
    owner_id: str
    name: str
    photo_key: str | None = None
    is_active: bool = True
    slug: str | None = None
    kind: ProductKind = ProductKind.SIMPLE
    price: Decimal
    old_price: Decimal | None = None
    description: str | None = None
    ingredients: str | None = None
    weight_g: int | None = None
    pieces: int | None = None
    kcal_per_100g: int | None = None
    spicy: bool = False
    standalone: bool = True
    new: bool = False
    published: bool = False
    archived: bool = False
    parts: tuple[ProductComponent, ...] = ()
    created_at: datetime | None = None
    updated_at: datetime | None = None
