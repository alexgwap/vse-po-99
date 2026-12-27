from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import TYPE_CHECKING
from uuid import uuid4

from dishka_faststream import setup_dishka
from faststream.rabbit import ExchangeType, RabbitBroker, RabbitExchange, RabbitQueue
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (  # noqa: TC002 - Dishka reads this annotation
    AsyncSession,
    async_sessionmaker,
)

from vse_po_99.infrastructure.db.models.outbox import Outbox

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable


class Signals:
    def __init__(self) -> None:
        self._counts_lock = asyncio.Lock()
        self._counts_snapshot: tuple[dict[str, int], dict[str, int]] | None = None
        self._counts_until = 0.0
        self._generation = 0
        self.listeners: set[asyncio.Queue] = set()

    @asynccontextmanager
    async def watch(self):
        queue = asyncio.Queue(maxsize=32)
        self.listeners.add(queue)
        try:
            yield queue
        finally:
            self.listeners.discard(queue)

    async def counts(
        self,
        user_id: str,
        load: Callable[[], Awaitable[tuple[dict[str, int], dict[str, int]]]],
    ) -> dict[str, int]:
        async with self._counts_lock:
            snapshot = self._counts_snapshot
            if snapshot is None or monotonic() >= self._counts_until:
                generation = self._generation
                snapshot = await load()
                if generation == self._generation:
                    self._counts_snapshot = snapshot
                    self._counts_until = monotonic() + 2
            shared, per_courier = snapshot
            return shared | {"mine": per_courier.get(user_id, 0)}

    def notify(self, event):
        self._generation += 1
        self._counts_until = 0.0
        for queue in self.listeners:
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(event)


class EventBus:
    def __init__(self, url, handler):
        self._handler = handler
        self.broker = RabbitBroker(url)
        self.exchange = RabbitExchange(
            "vse_po_99.orders.v1", type=ExchangeType.FANOUT, durable=True
        )
        self.started = False

    async def listen(self, container):
        setup_dishka(container, broker=self.broker, auto_inject=True)
        queue = RabbitQueue(
            f"vse_po_99.{uuid4()}", exclusive=True, auto_delete=True, durable=False
        )
        self.broker.subscriber(queue, self.exchange)(self._handler)
        await self.broker.start()
        self.started = True

    async def publisher(self):
        await self.broker.connect()
        await self.broker.declare_exchange(self.exchange)
        self.started = True


@dataclass
class Relay:
    factory: async_sessionmaker[AsyncSession]
    bus: EventBus

    async def flush(self, oid: str | None = None):
        if not self.bus.started:
            if oid:
                return
            await self.bus.publisher()
        stmt = select(Outbox).where(Outbox.sent.is_(None))
        if oid:
            stmt = stmt.where(Outbox.ticket == oid)
        async with self.factory.begin() as db:
            rows = await db.scalars(
                stmt.order_by(Outbox.id).limit(100).with_for_update(skip_locked=True)
            )
            for row in rows:
                payload = {
                    "schema": 1,
                    "id": row.id,
                    "ticket": row.ticket,
                    "version": row.version,
                    "action": row.action,
                }
                await self.bus.broker.publish(
                    payload,
                    exchange=self.bus.exchange,
                    message_id=row.id,
                    persist=True,
                    timeout=2,
                )
                row.sent = datetime.now(UTC)

    async def after_commit(self, oid: str):
        try:
            async with asyncio.timeout(3):
                await self.flush(oid)
        except Exception:
            logging.getLogger(__name__).warning("Outbox pending for %s", oid)
