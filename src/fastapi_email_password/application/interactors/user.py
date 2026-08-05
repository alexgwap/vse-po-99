import logging

from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.errors import UserNotFoundError
from fastapi_email_password.application.interfaces import (
    ObjectRemover,
    ProductReader,
    SessionStore,
    TransactionManager,
    UserCacheInvalidator,
    UserDeleter,
    UserReader,
    UserUpdater,
)
from fastapi_email_password.domain.user import User

logger = logging.getLogger(__name__)


class GetUserProfileInteractor:
    def __init__(self, reader: UserReader) -> None:
        self._reader = reader

    async def __call__(self, caller_id: str) -> User:
        user = await self._reader.read_by_id(caller_id)
        if user is None:
            raise UserNotFoundError()
        return user


class ListUsersInteractor:
    def __init__(self, reader: UserReader) -> None:
        self._reader = reader

    async def __call__(self, limit: int = 10, offset=0) -> list[User]:
        return await self._reader.read_many(limit, offset)


class UpdateUserProfileInteractor:
    def __init__(
        self,
        updater: UserUpdater,
        cache: UserCacheInvalidator,
        trx: TransactionManager,
    ) -> None:
        self._updater = updater
        self._cache = cache
        self._trx = trx

    async def __call__(
        self,
        caller_id: str,
        *,
        first_name: str | None,
        last_name: str | None,
    ) -> User:
        user = await self._updater.update(
            caller_id,
            UserUpdateDto(first_name=first_name, last_name=last_name),
        )
        if user is None:
            raise UserNotFoundError()
        await self._trx.commit()
        await self._cache.delete(caller_id)
        logger.info("Updated profile for user %s", caller_id)
        return user


class DeleteUserAccountInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        product_reader: ProductReader,
        user_deleter: UserDeleter,
        remover: ObjectRemover,
        sessions: SessionStore,
        cache: UserCacheInvalidator,
        trx: TransactionManager,
    ) -> None:
        self._user_reader = user_reader
        self._product_reader = product_reader
        self._user_deleter = user_deleter
        self._remover = remover
        self._sessions = sessions
        self._cache = cache
        self._trx = trx

    async def __call__(self, caller_id: str) -> None:
        logger.info("Deleting account for user %s", caller_id)
        user = await self._user_reader.read_by_id(caller_id)
        if user is None:
            raise UserNotFoundError()

        products = await self._product_reader.read_by_owner(caller_id)
        keys = [p.photo_key for p in products if p.photo_key is not None]
        if user.photo_key is not None:
            keys.append(user.photo_key)

        # Revoke sessions before deleting the row. AuthenticateInteractor does
        # not re-check that the user still exists, so revoking only after commit
        # would leave a crash window in which a deleted account keeps valid,
        # authenticatable sessions until they expire (up to the session TTL).
        revoked = await self._sessions.delete_all(caller_id)
        await self._user_deleter.delete(caller_id)
        await self._trx.commit()
        await self._cache.delete(caller_id)
        logger.info(
            "Deleted account for user %s (revoked %d session(s))",
            caller_id,
            len(revoked),
        )

        for key in keys:
            await self._remover.delete(key)
