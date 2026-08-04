from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_email_password.application.dto.product import ProductUpdateDto
from fastapi_email_password.application.interfaces import ProductCache, ProductGateway
from fastapi_email_password.domain.product import Product
from fastapi_email_password.infrastructure.gateways.invalidation import (
    PostCommitInvalidator,
)


class CachedProductGateway(ProductGateway):
    def __init__(
        self,
        db_gateway: ProductGateway,
        cache: ProductCache,
        session: AsyncSession,
    ) -> None:
        self._db_gateway = db_gateway
        self._cache = cache
        # Invalidate only once the interactor's transaction commits, so a
        # concurrent reader cannot re-cache the pre-update row (see invalidation).
        self._invalidator = PostCommitInvalidator(session, cache.delete)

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
        product = await self._db_gateway.update(product_id, dto)
        self._invalidator.schedule(product_id)
        return product

    async def delete(self, product_id: str) -> None:
        await self._db_gateway.delete(product_id)
        self._invalidator.schedule(product_id)

    async def set_photo_key(self, product_id: str, key: str | None) -> None:
        await self._db_gateway.set_photo_key(product_id, key)
        self._invalidator.schedule(product_id)
