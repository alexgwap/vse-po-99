from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from vse_po_99.application.dto.product import (
    PhotoKeyDto,
)
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    ImageConverter,
    ObjectWriter,
    ProductCacheInvalidator,
    ProductCatalogReader,
    ProductSaver,
    ProductUpdater,
    TaskManager,
    TransactionManager,
    UUIDGenerator,
)
from vse_po_99.application.interfaces.photo_upload_store import (  # noqa: TC001
    PhotoUploadStore,
)
from vse_po_99.application.interfaces.storage import StorageUnavailableError
from vse_po_99.domain.errors import RuleCode, RuleError

if TYPE_CHECKING:
    from vse_po_99.application.dto.product import (
        AvailabilityDto,
        ProductAvailabilityDto,
        ProductCardDto,
        ProductCreateDto,
        ProductDetailsDto,
        ProductPageDto,
        ProductSearchDto,
        ProductUpdateDto,
        ReplacePhotoDto,
    )
    from vse_po_99.domain.user import User


class CreateProductInteractor:
    def __init__(
        self,
        gateway: ProductSaver,
        trx: TransactionManager,
        uuid_generator: UUIDGenerator,
        cache: ProductCacheInvalidator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._uuid_generator = uuid_generator
        self._cache = cache

    async def __call__(self, dto: ProductCreateDto, user: User) -> ProductCardDto:
        author = user.require_admin()
        product = dto.to_domain(product_id=str(self._uuid_generator()), owner_id=author)
        result = await self._gateway.save(product)
        await self._trx.commit()
        await self._cache.delete(result.id)
        return result


class UpdateProductInteractor:
    def __init__(
        self,
        gateway: ProductUpdater,
        trx: TransactionManager,
        cache: ProductCacheInvalidator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._cache = cache

    async def __call__(self, dto: ProductUpdateDto, user: User) -> ProductCardDto:
        author = user.require_admin()
        existing = await self._gateway.lock(dto.id)
        product = dto.to_domain(
            product_id=existing.id,
            owner_id=existing.owner_id,
            photo_key=existing.photo_key,
            is_active=existing.is_active,
            created_at=existing.created_at,
            updated_at=existing.updated_at,
        )
        result = await self._gateway.update(author, product)
        await self._trx.commit()
        await self._cache.delete(dto.id)
        return result


class GetProductInteractor:
    def __init__(self, gateway: ProductCatalogReader) -> None:
        self._gateway = gateway

    async def __call__(
        self, product_id: str, user: User | None = None
    ) -> ProductDetailsDto:
        if user:
            user.require_staff()
        return await self._gateway.details(product_id, user is not None)


class ListProductsInteractor:
    def __init__(self, gateway: ProductCatalogReader) -> None:
        self._gateway = gateway

    async def __call__(
        self, dto: ProductSearchDto, user: User | None = None
    ) -> ProductPageDto:
        if user:
            user.require_staff()
        return await self._gateway.search(dto, user is not None)


class SetProductAvailabilityInteractor:
    def __init__(
        self,
        gateway: ProductUpdater,
        trx: TransactionManager,
        cache: ProductCacheInvalidator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._cache = cache

    async def __call__(
        self, dto: ProductAvailabilityDto, user: User
    ) -> AvailabilityDto:
        result = await self._gateway.set_availability(
            user.require_staff(), dto.id, dto.available
        )
        await self._trx.commit()
        await self._cache.delete(dto.id)
        return result


class ProcessMenuPhotoInteractor:
    def __init__(
        self,
        gateway: ProductUpdater,
        trx: TransactionManager,
        converter: ImageConverter,
        storage: ObjectWriter,
        uuid_generator: UUIDGenerator,
        cache: ProductCacheInvalidator,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._converter = converter
        self._storage = storage
        self._uuid_generator = uuid_generator
        self._cache = cache

    async def __call__(
        self, dto: ReplacePhotoDto, user: User, *, key: str | None = None
    ) -> PhotoKeyDto:
        author = user.require_admin()
        try:
            image = await self._converter.to_webp(dto.data)
        except (ValueError, OSError) as exc:
            raise RuleError(RuleCode.INVALID_PHOTO) from exc
        key = key or f"menu/{self._uuid_generator()}.webp"
        try:
            async with asyncio.timeout(15):
                await self._storage.put(key, image, "image/webp")
        except (StorageUnavailableError, TimeoutError) as exc:
            raise RuleError(RuleCode.MEDIA_UNAVAILABLE) from exc
        await self._gateway.replace_photo(author, dto.kind, dto.id, key)
        await self._trx.commit()
        if dto.kind == "product":
            await self._cache.delete(dto.id)
        return PhotoKeyDto(key=key)


class ReplacePhotoInteractor:
    def __init__(
        self,
        uploads: PhotoUploadStore,
        tasks: TaskManager,
        uuid_generator: UUIDGenerator,
    ) -> None:
        self._uploads = uploads
        self._tasks = tasks
        self._uuid_generator = uuid_generator

    async def __call__(self, dto: ReplacePhotoDto, user: User) -> PhotoKeyDto:
        author = user.require_admin()
        key = f"menu/{self._uuid_generator()}.webp"
        await self._uploads.put(key, dto.data)
        await self._tasks.process_photo(key, dto.kind, dto.id, author)
        return PhotoKeyDto(key=key)
