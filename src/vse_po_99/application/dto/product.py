from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime  # noqa: TC003 - Pydantic reads cached DTO annotations
from decimal import Decimal  # noqa: TC003 - Pydantic reads cached DTO annotations
from typing import TYPE_CHECKING

from vse_po_99.domain.product import Product, ProductKind

if TYPE_CHECKING:
    from vse_po_99.domain.product import ProductComponent


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductCreateDto:
    name: str
    slug: str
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

    def to_domain(
        self,
        *,
        product_id: str,
        owner_id: str,
        photo_key: str | None = None,
        is_active: bool = True,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> Product:
        return Product(
            id=product_id,
            owner_id=owner_id,
            photo_key=photo_key,
            is_active=is_active,
            name=self.name,
            slug=self.slug,
            kind=self.kind,
            price=self.price,
            old_price=self.old_price,
            description=self.description,
            ingredients=self.ingredients,
            weight_g=self.weight_g,
            pieces=self.pieces,
            kcal_per_100g=self.kcal_per_100g,
            spicy=self.spicy,
            standalone=self.standalone,
            new=self.new,
            published=self.published,
            archived=self.archived,
            parts=self.parts,
            created_at=created_at,
            updated_at=updated_at,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductUpdateDto(ProductCreateDto):
    id: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductSearchDto:
    q: str | None = None
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    available: bool | None = None
    new: bool | None = None
    spicy: bool | None = None
    discount: bool | None = None
    sections: tuple[str, ...] = ()
    sort: str = "price"
    offset: int = 0
    limit: int = 24


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductAvailabilityDto:
    id: str
    available: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class ReplacePhotoDto:
    id: str
    kind: str
    data: bytes


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductCardDto:
    id: str
    name: str
    slug: str | None
    kind: str
    price: Decimal
    old_price: Decimal | None
    ingredients: str | None
    photo: str | None
    is_active: bool
    weight_g: int | None
    kcal_per_100g: int | None
    pieces: int | None
    spicy: bool
    new: bool
    description: str | None
    standalone: bool
    archived: bool
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductDetailsDto(ProductCardDto):
    parts: list[dict]


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductPageDto:
    items: list[ProductCardDto]
    total: int
    next: int | None


@dataclass(frozen=True, slots=True, kw_only=True)
class AvailabilityDto:
    available: bool
    bundles: list[dict]


@dataclass(frozen=True, slots=True, kw_only=True)
class PhotoKeyDto:
    key: str
