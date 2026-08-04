"""Post-commit cache invalidation.

Invalidating a read-through cache *before* the DB transaction commits opens a
race: a concurrent reader can miss the cache, load the not-yet-committed (old)
row, and re-populate the cache with stale data that then survives until its TTL.

This helper defers invalidation until the owning transaction actually commits.
Write methods call :meth:`schedule`; an ``after_commit`` listener on the session
then drops the keys, so any stale entry re-cached during the write window is
evicted once the new data is visible. Deletions run as best-effort background
tasks (a missed delete is only ever bounded staleness, never wrong-after-commit).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class PostCommitInvalidator:
    def __init__(
        self, session: AsyncSession, delete: Callable[[str], Awaitable[None]]
    ) -> None:
        self._delete = delete
        self._pending: set[str] = set()
        self._tasks: set[asyncio.Task[None]] = set()
        sync_session = session.sync_session
        event.listen(sync_session, "after_commit", self._on_commit)
        event.listen(sync_session, "after_soft_rollback", self._on_rollback)

    def schedule(self, key: str) -> None:
        self._pending.add(key)

    def _on_rollback(self, session: object, previous_transaction: object) -> None:
        # The writes never landed; nothing to invalidate.
        self._pending.clear()

    def _on_commit(self, session: object) -> None:
        if not self._pending:
            return
        keys = list(self._pending)
        self._pending.clear()
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            logger.warning(
                "No running loop at commit; leaving %d key(s) to expire by TTL",
                len(keys),
            )
            return
        for key in keys:
            task = loop.create_task(self._safe_delete(key))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)

    async def _safe_delete(self, key: str) -> None:
        try:
            await self._delete(key)
        except Exception:
            logger.warning(
                "Post-commit cache invalidation failed for %s", key, exc_info=True
            )
