from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.domain.product import Product


class ProductCache(Protocol):
    async def get(self, product_id: str) -> Product | None: ...

    async def set(self, product: Product) -> None: ...

    async def delete(self, product_id: str) -> None: ...
