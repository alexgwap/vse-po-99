from unittest.mock import AsyncMock

import pytest

from vse_po_99.application.interactors.user import DeleteUserAccountInteractor
from vse_po_99.application.interfaces import (
    EmailChangeStore,
    EmailVerificationTokenStore,
    LoginChallengeStore,
    PasswordResetTokenStore,
    SessionStore,
    TransactionManager,
    UserCacheInvalidator,
    UserDeleter,
)

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]


@pytest.mark.parametrize("commit_fails", [False, True])
async def test_delete_account_cleans_session_data_only_after_commit(commit_fails):
    user_id = "account"
    gateway = AsyncMock(spec=UserDeleter)
    trx = AsyncMock(spec=TransactionManager)
    sessions = AsyncMock(spec=SessionStore)
    cache = AsyncMock(spec=UserCacheInvalidator)
    challenges = AsyncMock(spec=LoginChallengeStore)
    verification = AsyncMock(spec=EmailVerificationTokenStore)
    reset = AsyncMock(spec=PasswordResetTokenStore)
    email = AsyncMock(spec=EmailChangeStore)
    cleanup = (
        sessions.delete_all,
        cache.delete,
        challenges.invalidate,
        verification.invalidate,
        reset.invalidate,
        email.invalidate,
    )

    async def commit():
        gateway.delete.assert_awaited_once_with(user_id)
        for operation in cleanup:
            operation.assert_not_awaited()
        if commit_fails:
            raise RuntimeError("commit failed")

    trx.commit.side_effect = commit
    sessions.delete_all.side_effect = RuntimeError("session store unavailable")
    delete = DeleteUserAccountInteractor(
        gateway, sessions, cache, challenges, verification, reset, email, trx
    )
    if commit_fails:
        with pytest.raises(RuntimeError, match="commit failed"):
            await delete(user_id)
        for operation in cleanup:
            operation.assert_not_awaited()
    else:
        await delete(user_id)
        for operation in cleanup:
            operation.assert_awaited_once_with(user_id)
