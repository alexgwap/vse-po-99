from __future__ import annotations

from fastapi_email_password.application.dto.user import UserUpdateDto
from fastapi_email_password.application.errors import UserNotFoundError
from fastapi_email_password.application.interfaces import (
    TransactionManager,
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
