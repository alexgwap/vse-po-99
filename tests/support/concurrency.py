from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


async def wait_for_postgres_lock(
    observer: AsyncSession, *, holder: int, contender: int
) -> None:
    while not await observer.scalar(  # noqa: ASYNC110
        text("SELECT :holder = ANY(pg_blocking_pids(:contender))"),
        {"holder": holder, "contender": contender},
    ):
        # PostgreSQL exposes the lock through a query, not an asyncio event.
        await asyncio.sleep(0.01)
