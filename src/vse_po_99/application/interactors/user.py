from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from vse_po_99.application.dto.user import UserUpdateDto
from vse_po_99.application.errors import UserNotFoundError
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    EmailChangeStore,
    EmailVerificationTokenStore,
    LoginChallengeStore,
    PasswordResetTokenStore,
    SessionStore,
    TransactionManager,
    UserCacheInvalidator,
    UserDeleter,
    UserReader,
    UserUpdater,
)

if TYPE_CHECKING:
    from vse_po_99.domain.user import User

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
        first_name: str | None = None,
        last_name: str | None = None,
        phone: str | None = None,
    ) -> User:
        user = await self._updater.update(
            caller_id,
            UserUpdateDto(first_name=first_name, last_name=last_name, phone=phone),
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
        user_deleter: UserDeleter,
        sessions: SessionStore,
        cache: UserCacheInvalidator,
        challenges: LoginChallengeStore,
        verification: EmailVerificationTokenStore,
        reset: PasswordResetTokenStore,
        email_changes: EmailChangeStore,
        trx: TransactionManager,
    ) -> None:
        self._user_deleter = user_deleter
        self._sessions = sessions
        self._cache = cache
        self._challenges = challenges
        self._verification = verification
        self._reset = reset
        self._email_changes = email_changes
        self._trx = trx

    async def __call__(self, caller_id: str) -> None:
        await self._user_deleter.delete(caller_id)
        await self._trx.commit()
        # PostgreSQL now rejects access even if a Redis cleanup fails.
        results = await asyncio.gather(
            self._sessions.delete_all(caller_id),
            self._cache.delete(caller_id),
            self._challenges.invalidate(caller_id),
            self._verification.invalidate(caller_id),
            self._reset.invalidate(caller_id),
            self._email_changes.invalidate(caller_id),
            return_exceptions=True,
        )
        for result in results:
            if isinstance(result, BaseException):
                logger.warning(
                    "Account cleanup failed for user %s (%s)",
                    caller_id,
                    type(result).__name__,
                )
