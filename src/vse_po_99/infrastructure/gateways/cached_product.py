from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.interfaces import (
    ProductReader,
)

if TYPE_CHECKING:
    from vse_po_99.application.interfaces import (
        ProductCacheReader,
    )
    from vse_po_99.domain.product import Product


class CachedProductGateway(ProductReader):
    """Cache individual reads. Product write interactors invalidate after commit."""

    def __init__(self, db_gateway: ProductReader, cache: ProductCacheReader) -> None:
        self._db_gateway = db_gateway
        self._cache = cache

    async def read_by_id(self, product_id: str) -> Product | None:
        generation = await self._cache.generation(product_id)
        if generation is None:
            return await self._db_gateway.read_by_id(product_id)
        cached = await self._cache.get(product_id, generation)
        if cached is not None:
            return cached
        product = await self._db_gateway.read_by_id(product_id)
        if product is not None:
            await self._cache.set(product, generation)
        return product

    async def read_by_owner(self, owner_id: str) -> list[Product]:
        return await self._db_gateway.read_by_owner(owner_id)
