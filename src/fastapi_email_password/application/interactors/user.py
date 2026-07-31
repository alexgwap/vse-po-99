from __future__ import annotations

from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.errors import UserNotFoundError
from fastapi_email_password.application.interfaces import (
    ObjectRemover,
    ProductReader,
    SessionStore,
    TransactionManager,
    UserDeleter,
    UserReader,
    UserUpdater,
)
from fastapi_email_password.domain.user import User


class GetUserProfileInteractor:
    def __init__(self, reader: UserReader) -> None:
        self._reader = reader

    async def __call__(self, caller_id: str) -> User:
        user = await self._reader.read_by_id(caller_id)
        if user is None:
            raise UserNotFoundError()
        return user


class UpdateUserProfileInteractor:
    def __init__(self, updater: UserUpdater, trx: TransactionManager) -> None:
        self._updater = updater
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
        return user


class DeleteUserAccountInteractor:
    def __init__(
        self,
        user_reader: UserReader,
        product_reader: ProductReader,
        user_deleter: UserDeleter,
        remover: ObjectRemover,
        sessions: SessionStore,
        trx: TransactionManager,
    ) -> None:
        self._user_reader = user_reader
        self._product_reader = product_reader
        self._user_deleter = user_deleter
        self._remover = remover
        self._sessions = sessions
        self._trx = trx

    async def __call__(self, caller_id: str) -> None:
        user = await self._user_reader.read_by_id(caller_id)
        if user is None:
            raise UserNotFoundError()

        products = await self._product_reader.read_by_owner(caller_id)
        keys = [p.photo_key for p in products if p.photo_key is not None]
        if user.photo_key is not None:
            keys.append(user.photo_key)

        await self._user_deleter.delete(caller_id)
        await self._trx.commit()  # DB ON DELETE CASCADE removes owned products

        for key in keys:
            await self._remover.delete(key)
        await self._sessions.delete_all(caller_id)
