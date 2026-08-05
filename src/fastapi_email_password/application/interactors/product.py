from __future__ import annotations

import logging
from dataclasses import asdict
from typing import TYPE_CHECKING

from fastapi_email_password.application.errors import AccessDeniedError
from fastapi_email_password.application.interfaces import (
    ProductCacheInvalidator,
    ProductDeleter,
    ProductReader,
    ProductSaver,
    ProductUpdater,
    TransactionManager,
    UUIDGenerator,
)
from fastapi_email_password.domain.product import Product

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.product import (
        ProductCreateDto,
        ProductUpdateDto,
    )

logger = logging.getLogger(__name__)


class CreateProductInteractor:
    def __init__(
        self,
        gateway: ProductSaver,
        trx: TransactionManager,
        uuid_generator: UUIDGenerator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._uuid_generator = uuid_generator

    async def __call__(self, dto: ProductCreateDto, caller_id: str) -> Product:
        product = Product(
            id=str(self._uuid_generator()),
            owner_id=caller_id,
            **asdict(dto),
        )
        await self._gateway.save(product)
        await self._trx.commit()
        logger.info("Created product %s for owner %s", product.id, caller_id)
        return product


class GetProductInteractor:
    def __init__(self, gateway: ProductReader) -> None:
        self._gateway = gateway

    async def __call__(self, product_id: str) -> Product | None:
        return await self._gateway.read_by_id(product_id)


class ListProductsInteractor:
    def __init__(self, gateway: ProductReader) -> None:
        self._gateway = gateway

    async def __call__(self, limit: int = 10, offset: int = 0) -> list[Product]:
        return await self._gateway.read_many(limit, offset)


class UpdateProductInteractor:
    def __init__(
        self,
        reader: ProductReader,
        gateway: ProductUpdater,
        cache: ProductCacheInvalidator,
        trx: TransactionManager,
    ) -> None:
        self._reader = reader
        self._gateway = gateway
        self._cache = cache
        self._trx = trx

    async def __call__(
        self, product_id: str, dto: ProductUpdateDto, caller_id: str
    ) -> Product | None:
        existing = await self._reader.read_by_id(product_id)
        if existing is None:
            return None
        if existing.owner_id != caller_id:
            logger.warning(
                "Access denied: user %s tried to update product %s owned by %s",
                caller_id,
                product_id,
                existing.owner_id,
            )
            raise AccessDeniedError()
        product = await self._gateway.update(product_id, dto)
        if product is None:
            return None
        await self._trx.commit()
        await self._cache.delete(product_id)
        logger.info("Updated product %s", product_id)
        return product


class DeleteProductInteractor:
    def __init__(
        self,
        reader: ProductReader,
        gateway: ProductDeleter,
        cache: ProductCacheInvalidator,
        trx: TransactionManager,
    ) -> None:
        self._reader = reader
        self._gateway = gateway
        self._cache = cache
        self._trx = trx

    async def __call__(self, product_id: str, caller_id: str) -> None:
        existing = await self._reader.read_by_id(product_id)
        if existing is None:
            return
        if existing.owner_id != caller_id:
            logger.warning(
                "Access denied: user %s tried to delete product %s owned by %s",
                caller_id,
                product_id,
                existing.owner_id,
            )
            raise AccessDeniedError()
        await self._gateway.delete(product_id)
        await self._trx.commit()
        await self._cache.delete(product_id)
        logger.info("Deleted product %s", product_id)
