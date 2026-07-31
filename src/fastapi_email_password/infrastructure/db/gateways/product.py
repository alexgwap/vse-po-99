from dataclasses import asdict

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_email_password.application.dto.product import ProductUpdateDto
from fastapi_email_password.application.interfaces import (
    ProductDeleter,
    ProductReader,
    ProductSaver,
    ProductUpdater,
)
from fastapi_email_password.domain.product import Product as ProductEntity
from fastapi_email_password.infrastructure.db.mappers.product import ProductDBMapper
from fastapi_email_password.infrastructure.db.models.product import Product


class ProductGateway(ProductReader, ProductSaver, ProductUpdater, ProductDeleter):
    _mapper = ProductDBMapper()

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, product: ProductEntity) -> None:
        self._session.add(Product(**asdict(product)))
        await self._session.flush()

    async def read_by_id(self, product_id: str) -> ProductEntity | None:
        model = await self._get_model(product_id)
        if model is None:
            return None
        return self._mapper.to_domain(model)

    async def read_many(
        self, limit: int = 10, offset: int = 0
    ) -> list[ProductEntity]:
        stmt = select(Product).offset(offset).limit(limit)
        result = await self._session.execute(stmt)
        return [self._mapper.to_domain(model) for model in result.scalars().all()]

    async def read_by_owner(self, owner_id: str) -> list[ProductEntity]:
        stmt = select(Product).where(Product.owner_id == owner_id)
        result = await self._session.execute(stmt)
        return [self._mapper.to_domain(m) for m in result.scalars().all()]

    async def update(
        self, product_id: str, dto: ProductUpdateDto
    ) -> ProductEntity | None:
        model = await self._get_model(product_id)
        if model is None:
            return None
        for field, value in asdict(dto).items():
            if value is not None:
                setattr(model, field, value)
        await self._session.flush()
        return self._mapper.to_domain(model)

    async def delete(self, product_id: str) -> None:
        await self._session.execute(
            delete(Product).where(Product.id == product_id)
        )

    async def set_photo_key(self, product_id: str, key: str | None) -> None:
        model = await self._get_model(product_id)
        if model is None:
            return
        model.photo_key = key
        await self._session.flush()

    async def _get_model(self, product_id: str) -> Product | None:
        stmt = select(Product).where(Product.id == product_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
