from __future__ import annotations

from pydantic import BaseModel

from fastapi_email_password.application.interfaces import PublicUrlBuilder
from fastapi_email_password.domain.product import Product


class ProductCreateRequest(BaseModel):
    name: str
    price: int
    description: str | None = None
    is_active: bool = True


class ProductUpdateRequest(BaseModel):
    name: str | None = None
    price: int | None = None
    description: str | None = None
    is_active: bool | None = None


class ProductResponse(BaseModel):
    id: str
    name: str
    price: int
    description: str | None = None
    photo_url: str | None = None
    is_active: bool

    @classmethod
    def from_domain(
        cls, product: Product, url_builder: PublicUrlBuilder
    ) -> ProductResponse:
        return cls(
            id=product.id,
            name=product.name,
            price=product.price,
            description=product.description,
            photo_url=(
                url_builder.public_url(product.photo_key)
                if product.photo_key is not None
                else None
            ),
            is_active=product.is_active,
        )
