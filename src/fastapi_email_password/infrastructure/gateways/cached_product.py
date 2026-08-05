from fastapi_email_password.application.dto.product import ProductUpdateDto
from fastapi_email_password.application.interfaces import (
    ProductCacheReader,
    ProductGateway,
)
from fastapi_email_password.domain.product import Product


class CachedProductGateway(ProductGateway):
    """Read-through cache over the DB gateway.

    Only ``read_by_id`` is cached. Writes delegate straight to the DB gateway;
    invalidation is the interactor's job, done after the transaction commits
    (see the cache invalidator interfaces).
    """

    def __init__(self, db_gateway: ProductGateway, cache: ProductCacheReader) -> None:
        self._db_gateway = db_gateway
        self._cache = cache

    async def save(self, product: Product) -> None:
        await self._db_gateway.save(product)

    async def read_by_id(self, product_id: str) -> Product | None:
        cached = await self._cache.get(product_id)
        if cached is not None:
            return cached
        product = await self._db_gateway.read_by_id(product_id)
        if product is not None:
            await self._cache.set(product)
        return product

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[Product]:
        return await self._db_gateway.read_many(limit, offset)

    async def read_by_owner(self, owner_id: str) -> list[Product]:
        return await self._db_gateway.read_by_owner(owner_id)

    async def update(self, product_id: str, dto: ProductUpdateDto) -> Product | None:
        return await self._db_gateway.update(product_id, dto)

    async def delete(self, product_id: str) -> None:
        await self._db_gateway.delete(product_id)

    async def set_photo_key(self, product_id: str, key: str | None) -> None:
        await self._db_gateway.set_photo_key(product_id, key)
