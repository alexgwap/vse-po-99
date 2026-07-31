from fastapi_email_password.domain.product import Product as ProductEntity
from fastapi_email_password.infrastructure.db.models.product import Product


class ProductDBMapper:
    def to_domain(self, obj: Product) -> ProductEntity:
        return ProductEntity(
            id=obj.id,
            owner_id=obj.owner_id,
            name=obj.name,
            price=obj.price,
            description=obj.description,
            photo_key=obj.photo_key,
            is_active=obj.is_active,
        )
