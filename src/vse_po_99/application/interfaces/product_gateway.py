from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.product import (
        AvailabilityDto,
        ProductCardDto,
        ProductDetailsDto,
        ProductPageDto,
        ProductSearchDto,
    )
    from vse_po_99.domain.product import Product


class ProductReader(Protocol):
    async def read_by_owner(self, owner_id: str) -> list[Product]: ...
    async def read_by_id(self, product_id: str) -> Product | None: ...


class ProductCatalogReader(Protocol):
    async def search(
        self, filters: ProductSearchDto, internal: bool
    ) -> ProductPageDto: ...
    async def details(self, product_id: str, internal: bool) -> ProductDetailsDto: ...


class ProductSaver(Protocol):
    async def save(self, product: Product) -> ProductCardDto: ...


class ProductUpdater(Protocol):
    async def lock(self, product_id: str) -> Product: ...
    async def update(self, author: str, product: Product) -> ProductCardDto: ...

    async def set_availability(
        self, author: str, product_id: str, available: bool
    ) -> AvailabilityDto: ...
    async def replace_photo(
        self, author: str, kind: str, product_id: str, key: str
    ) -> None: ...


class ProductGateway(
    ProductReader, ProductCatalogReader, ProductSaver, ProductUpdater, Protocol
): ...
