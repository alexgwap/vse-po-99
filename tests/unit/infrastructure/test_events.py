import asyncio

import pytest

from vse_po_99.infrastructure.events import Signals

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]


async def test_sse_buffer_keeps_most_recent_signals_and_unsubscribes():
    signals = Signals()
    async with signals.watch() as events:
        for i in range(40):
            signals.notify({"id": i})
        assert [events.get_nowait()["id"] for _ in range(32)] == list(range(8, 40))
        assert events.empty()
    assert not signals.listeners


async def test_counts_are_shared_without_leaking_personal_courier_count():
    signals = Signals()
    executions = 0

    async def load():
        nonlocal executions
        executions += 1
        return {"ready": 2}, {"one": 1, "two": 3}

    assert await signals.counts("one", load) == {"ready": 2, "mine": 1}
    assert await signals.counts("two", load) == {"ready": 2, "mine": 3}
    assert await signals.counts("other", load) == {"ready": 2, "mine": 0}
    assert executions == 1
    signals.notify({"id": "changed"})
    assert await signals.counts("one", load) == {"ready": 2, "mine": 1}
    assert executions == 2


async def test_invalidation_during_read_prevents_caching_old_counts():
    signals = Signals()
    started = asyncio.Event()
    release = asyncio.Event()

    async def old():
        started.set()
        await release.wait()
        return {"ready": 1}, {}

    async def fresh():
        return {"ready": 2}, {}

    async with asyncio.timeout(3):
        async with asyncio.TaskGroup() as group:
            loading = group.create_task(signals.counts("staff", old))
            await started.wait()
            signals.notify({"id": "changed"})
            release.set()

    assert loading.result() == {"ready": 1, "mine": 0}
    assert await signals.counts("staff", fresh) == {"ready": 2, "mine": 0}
