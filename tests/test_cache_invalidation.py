"""Tests for the post-commit cache invalidation (bug fix #2).

The contract: a scheduled key is invalidated only when the transaction's
``after_commit`` fires -- never merely on ``schedule()`` (which would reopen the
stale-re-cache race) and never on rollback.
"""

import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi_email_password.infrastructure.gateways.invalidation import (
    PostCommitInvalidator,
)


class _RecordingCache:
    def __init__(self) -> None:
        self.deleted: list[str] = []

    async def delete(self, key: str) -> None:
        self.deleted.append(key)


async def _drain() -> None:
    # Let the loop run the fire-and-forget deletion tasks to completion.
    await asyncio.sleep(0)
    await asyncio.sleep(0)


async def test_schedule_does_not_invalidate_before_commit() -> None:
    cache = _RecordingCache()
    inv = PostCommitInvalidator(AsyncSession(), cache.delete)

    inv.schedule("user:1")
    await _drain()

    assert cache.deleted == []  # nothing until commit


async def test_commit_invalidates_scheduled_keys() -> None:
    cache = _RecordingCache()
    session = AsyncSession()
    inv = PostCommitInvalidator(session, cache.delete)

    inv.schedule("user:1")
    inv.schedule("user:2")
    inv._on_commit(session.sync_session)  # what after_commit fires
    await _drain()

    assert sorted(cache.deleted) == ["user:1", "user:2"]


async def test_rollback_discards_scheduled_keys() -> None:
    cache = _RecordingCache()
    session = AsyncSession()
    inv = PostCommitInvalidator(session, cache.delete)

    inv.schedule("user:1")
    inv._on_rollback(session.sync_session, None)
    inv._on_commit(session.sync_session)
    await _drain()

    assert cache.deleted == []


async def test_delete_failures_are_swallowed() -> None:
    class _Boom:
        async def delete(self, key: str) -> None:
            raise RuntimeError("redis down")

    session = AsyncSession()
    inv = PostCommitInvalidator(session, _Boom().delete)
    inv.schedule("user:1")
    inv._on_commit(session.sync_session)
    await _drain()  # must not raise


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
