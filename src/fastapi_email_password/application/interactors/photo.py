from __future__ import annotations

import logging

from fastapi_email_password.application.dto.photo import (
    PhotoOwnerType,
    PhotoUploadPolicy,
    PresignedUpload,
    UploadIntent,
)
from fastapi_email_password.application.errors import (
    AccessDeniedError,
    FileTooLargeError,
    InvalidContentTypeError,
    PhotoNotFoundError,
    PhotoOwnerNotFoundError,
    UploadForbiddenError,
    UploadIntentNotFoundError,
    UploadObjectMissingError,
)
from fastapi_email_password.application.interfaces import (
    ObjectReader,
    ObjectRemover,
    ProductCacheInvalidator,
    ProductReader,
    ProductUpdater,
    PublicUrlBuilder,
    TaskManager,
    TransactionManager,
    UploadIntentStore,
    UploadUrlIssuer,
    UserCacheInvalidator,
    UserReader,
    UserUpdater,
    UUIDGenerator,
)

logger = logging.getLogger(__name__)


async def _read_photo_key(
    owner_type: PhotoOwnerType,
    owner_id: str,
    user_reader: UserReader,
    product_reader: ProductReader,
) -> tuple[bool, str | None]:
    """Return ``(owner_exists, photo_key)`` for the given owner."""
    if owner_type is PhotoOwnerType.USER:
        owner = await user_reader.read_by_id(owner_id)
    else:
        owner = await product_reader.read_by_id(owner_id)
    if owner is None:
        return False, None
    return True, owner.photo_key


class RequestPhotoUploadInteractor:
    def __init__(
        self,
        issuer: UploadUrlIssuer,
        intents: UploadIntentStore,
        uuid_generator: UUIDGenerator,
        policy: PhotoUploadPolicy,
    ) -> None:
        self._issuer = issuer
        self._intents = intents
        self._uuid_generator = uuid_generator
        self._policy = policy

    async def __call__(
        self,
        *,
        content_type: str,
        size: int,
        owner_type: PhotoOwnerType,
        owner_id: str,
        created_by: str,
    ) -> PresignedUpload:
        if content_type not in self._policy.allowed_content_types:
            logger.info("Upload rejected: unsupported content type %s", content_type)
            raise InvalidContentTypeError()
        if size <= 0 or size > self._policy.max_bytes:
            logger.info("Upload rejected: invalid size %d bytes", size)
            raise FileTooLargeError()

        key = f"{owner_type.value}/{self._uuid_generator()}"
        presigned = await self._issuer.issue(key, content_type)
        await self._intents.create(
            UploadIntent(
                key=key,
                owner_type=owner_type,
                owner_id=owner_id,
                content_type=content_type,
                created_by=created_by,
            )
        )
        logger.info(
            "Issued upload intent %s for %s owner %s",
            key,
            owner_type.value,
            owner_id,
        )
        return presigned


class CompletePhotoUploadInteractor:
    def __init__(
        self,
        intents: UploadIntentStore,
        objects: ObjectReader,
        user_reader: UserReader,
        product_reader: ProductReader,
        user_updater: UserUpdater,
        product_updater: ProductUpdater,
        user_cache: UserCacheInvalidator,
        product_cache: ProductCacheInvalidator,
        remover: ObjectRemover,
        task_manager: TaskManager,
        trx: TransactionManager,
    ) -> None:
        self._intents = intents
        self._objects = objects
        self._user_reader = user_reader
        self._product_reader = product_reader
        self._user_updater = user_updater
        self._product_updater = product_updater
        self._user_cache = user_cache
        self._product_cache = product_cache
        self._remover = remover
        self._task_manager = task_manager
        self._trx = trx

    async def __call__(self, *, key: str, caller_id: str) -> None:
        intent = await self._intents.consume(key)
        if intent is None:
            logger.info("Upload complete failed: no intent for key %s", key)
            raise UploadIntentNotFoundError()
        if intent.created_by != caller_id:
            logger.warning(
                "Upload forbidden: user %s completing intent created by %s",
                caller_id,
                intent.created_by,
            )
            raise UploadForbiddenError()
        if await self._objects.head(key) is None:
            logger.warning("Upload complete failed: object missing for key %s", key)
            raise UploadObjectMissingError()

        exists, old_key = await _read_photo_key(
            intent.owner_type,
            intent.owner_id,
            self._user_reader,
            self._product_reader,
        )
        if not exists:
            logger.warning("Upload complete failed: owner %s gone", intent.owner_id)
            raise PhotoOwnerNotFoundError()

        if intent.owner_type is PhotoOwnerType.PRODUCT:
            product = await self._product_reader.read_by_id(intent.owner_id)
            if product is not None and product.owner_id != caller_id:
                logger.warning(
                    "Access denied: user %s completing photo for product %s",
                    caller_id,
                    intent.owner_id,
                )
                raise AccessDeniedError()

        if intent.owner_type is PhotoOwnerType.USER:
            await self._user_updater.set_photo_key(intent.owner_id, key)
            await self._trx.commit()
            await self._user_cache.delete(intent.owner_id)
        else:
            await self._product_updater.set_photo_key(intent.owner_id, key)
            await self._trx.commit()
            await self._product_cache.delete(intent.owner_id)
        logger.info(
            "Attached photo %s to %s owner %s",
            key,
            intent.owner_type.value,
            intent.owner_id,
        )

        if old_key is not None and old_key != key:
            await self._remover.delete(old_key)
        await self._task_manager.process_photo(key)


class GetPhotoUrlInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        product_reader: ProductReader,
        url_builder: PublicUrlBuilder,
    ) -> None:
        self._user_reader = user_reader
        self._product_reader = product_reader
        self._url_builder = url_builder

    async def __call__(self, *, owner_type: PhotoOwnerType, owner_id: str) -> str:
        _, photo_key = await _read_photo_key(
            owner_type, owner_id, self._user_reader, self._product_reader
        )
        if photo_key is None:
            raise PhotoNotFoundError()
        return self._url_builder.public_url(photo_key)


class DeletePhotoInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        product_reader: ProductReader,
        user_updater: UserUpdater,
        product_updater: ProductUpdater,
        user_cache: UserCacheInvalidator,
        product_cache: ProductCacheInvalidator,
        remover: ObjectRemover,
        trx: TransactionManager,
    ) -> None:
        self._user_reader = user_reader
        self._product_reader = product_reader
        self._user_updater = user_updater
        self._product_updater = product_updater
        self._user_cache = user_cache
        self._product_cache = product_cache
        self._remover = remover
        self._trx = trx

    async def __call__(self, *, owner_type: PhotoOwnerType, owner_id: str) -> None:
        _, photo_key = await _read_photo_key(
            owner_type, owner_id, self._user_reader, self._product_reader
        )
        if photo_key is None:
            return

        if owner_type is PhotoOwnerType.USER:
            await self._user_updater.set_photo_key(owner_id, None)
            await self._trx.commit()
            await self._user_cache.delete(owner_id)
        else:
            await self._product_updater.set_photo_key(owner_id, None)
            await self._trx.commit()
            await self._product_cache.delete(owner_id)
        await self._remover.delete(photo_key)
        logger.info("Deleted photo for %s owner %s", owner_type.value, owner_id)
