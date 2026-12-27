from dataclasses import dataclass, field
from datetime import datetime  # noqa: TC003 - Polyfactory reads this annotation
from decimal import Decimal  # noqa: TC003 - Polyfactory reads this annotation
from enum import StrEnum

from vse_po_99.domain.errors import RuleCode, require


class ProductKind(StrEnum):
    SIMPLE = "SIMPLE"
    BUNDLE = "BUNDLE"


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductComponent:
    id: str
    quantity: int

    def __post_init__(self):
        require(self.quantity > 0, RuleCode.INVALID_PORTIONS)


@dataclass(frozen=True, slots=True, kw_only=True)
class Product:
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
    created_at: datetime | None = field(default=None, compare=False)
    updated_at: datetime | None = field(default=None, compare=False)

    def __post_init__(self):
        require(isinstance(self.kind, ProductKind), RuleCode.INVALID_KIND)
        require(
            self.price > 0 and (self.old_price is None or self.old_price > self.price),
            RuleCode.INVALID_DISCOUNT,
        )
        require(
            not self.parts or self.kind == ProductKind.BUNDLE,
            RuleCode.SIMPLE_WITH_PARTS,
        )
        require(
            not self.published or self.kind == ProductKind.SIMPLE or self.parts,
            RuleCode.EMPTY_BUNDLE,
        )
        require(all(part.id != self.id for part in self.parts), RuleCode.INVALID_PARTS)
        require(
            len(self.parts) == len({p.id for p in self.parts}), RuleCode.DUPLICATE_PART
        )

        require(
            not self.published or (self.photo_key and self.slug and not self.archived),
            RuleCode.PHOTO_OR_ARCHIVE,
        )
