from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.dto.product import ProductCardDto
from vse_po_99.domain.product import Product as ProductEntity
from vse_po_99.domain.product import ProductComponent, ProductKind

if TYPE_CHECKING:
    from vse_po_99.application.interfaces import PublicUrlBuilder
    from vse_po_99.infrastructure.db.models.product import Product


class ProductDBMapper:
    def to_domain(self, obj: Product, parts: list[dict]) -> ProductEntity:
        return ProductEntity(
            id=obj.id,
            owner_id=obj.owner_id,
            name=obj.name,
            price=obj.price,
            description=obj.description,
            photo_key=obj.photo_key,
            is_active=obj.is_active,
            slug=obj.slug,
            kind=ProductKind(obj.kind),
            ingredients=obj.ingredients,
            old_price=obj.old_price,
            weight_g=obj.weight_g,
            pieces=obj.pieces,
            kcal_per_100g=obj.kcal_per_100g,
            spicy=obj.spicy,
            standalone=obj.standalone,
            new=obj.new,
            published=obj.published_at is not None,
            archived=obj.archived,
            parts=tuple(
                ProductComponent(id=p["id"], quantity=p["quantity"]) for p in parts
            ),
            created_at=obj.created_at,
            updated_at=obj.updated_at,
        )

    def to_card(self, obj: Product, urls: PublicUrlBuilder) -> ProductCardDto:
        return ProductCardDto(
            id=obj.id,
            name=obj.name,
            price=obj.price,
            description=obj.description,
            photo=urls.public_url(obj.photo_key) if obj.photo_key else None,
            is_active=obj.is_active,
            slug=obj.slug,
            kind=obj.kind,
            ingredients=obj.ingredients,
            old_price=obj.old_price,
            weight_g=obj.weight_g,
            pieces=obj.pieces,
            kcal_per_100g=obj.kcal_per_100g,
            spicy=obj.spicy,
            standalone=obj.standalone,
            new=obj.new,
            published_at=obj.published_at,
            archived=obj.archived,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
        )
