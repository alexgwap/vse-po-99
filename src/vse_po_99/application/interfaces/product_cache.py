from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.domain.product import Product


class ProductCacheReader(Protocol):
    async def generation(self, product_id: str) -> str | None: ...

    async def get(self, product_id: str, generation: str) -> Product | None: ...

    async def set(self, product: Product, generation: str) -> None: ...


class ProductCacheInvalidator(Protocol):
    async def delete(self, product_id: str) -> None:
        """Evict the cached product.

        Best-effort: never raises. A failed delete is bounded staleness (until
        TTL), not a failed request, so callers invalidate after commit without
        wrapping.
        """
        ...


class ProductCache(ProductCacheReader, ProductCacheInvalidator, Protocol): ...
