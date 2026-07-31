from __future__ import annotations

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
    ProductReader,
    ProductUpdater,
    PublicUrlBuilder,
    TaskManager,
    TransactionManager,
    UploadIntentStore,
    UploadUrlIssuer,
    UserReader,
    UserUpdater,
    UUIDGenerator,
)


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
            raise InvalidContentTypeError()
        if size <= 0 or size > self._policy.max_bytes:
            raise FileTooLargeError()

        key = f"{self._policy.key_prefix}/{self._uuid_generator()}"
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
        self._remover = remover
        self._task_manager = task_manager
        self._trx = trx

    async def __call__(self, *, key: str, caller_id: str) -> None:
        intent = await self._intents.consume(key)
        if intent is None:
            raise UploadIntentNotFoundError()
        if intent.created_by != caller_id:
            raise UploadForbiddenError()
        if await self._objects.head(key) is None:
            raise UploadObjectMissingError()

        exists, old_key = await _read_photo_key(
            intent.owner_type,
            intent.owner_id,
            self._user_reader,
            self._product_reader,
        )
        if not exists:
            raise PhotoOwnerNotFoundError()

        if intent.owner_type is PhotoOwnerType.PRODUCT:
            product = await self._product_reader.read_by_id(intent.owner_id)
            if product is not None and product.owner_id != caller_id:
                raise AccessDeniedError()

        if intent.owner_type is PhotoOwnerType.USER:
            await self._user_updater.set_photo_key(intent.owner_id, key)
        else:
            await self._product_updater.set_photo_key(intent.owner_id, key)
        await self._trx.commit()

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
        remover: ObjectRemover,
        trx: TransactionManager,
    ) -> None:
        self._user_reader = user_reader
        self._product_reader = product_reader
        self._user_updater = user_updater
        self._product_updater = product_updater
        self._remover = remover
        self._trx = trx

    async def __call__(self, *, owner_type: PhotoOwnerType, owner_id: str) -> None:
        _, photo_key = await _read_photo_key(
            owner_type, owner_id, self._user_reader, self._product_reader
        )
        if photo_key is None:
            return  # nothing attached — idempotent no-op

        if owner_type is PhotoOwnerType.USER:
            await self._user_updater.set_photo_key(owner_id, None)
        else:
            await self._product_updater.set_photo_key(owner_id, None)
        await self._trx.commit()
        await self._remover.delete(photo_key)
