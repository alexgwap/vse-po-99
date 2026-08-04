from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.product import ProductUpdateDto
    from fastapi_email_password.domain.product import Product


class ProductReader(Protocol):
    async def read_by_id(self, product_id: str) -> Product | None: ...

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[Product]: ...

    async def read_by_owner(self, owner_id: str) -> list[Product]: ...


class ProductSaver(Protocol):
    async def save(self, product: Product) -> None: ...


class ProductUpdater(Protocol):
    async def update(
        self, product_id: str, dto: ProductUpdateDto
    ) -> Product | None: ...

    async def set_photo_key(self, product_id: str, key: str | None) -> None: ...


class ProductDeleter(Protocol):
    async def delete(self, product_id: str) -> None: ...


class ProductGateway(
    ProductReader, ProductSaver, ProductUpdater, ProductDeleter, Protocol
): ...
