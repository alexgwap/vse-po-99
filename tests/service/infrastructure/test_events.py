import asyncio

import pytest
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import Session

from vse_po_99.infrastructure.db.models.outbox import Outbox
from vse_po_99.infrastructure.events import EventBus, Relay, Signals

pytestmark = [pytest.mark.service, pytest.mark.postgres, pytest.mark.asyncio]


async def test_relay_republishes_same_message_when_mark_sent_fails(app, shop, pg_shop):
    del shop  # Fixture mounts the live broker and its Dishka container.
    order = await pg_shop.checkout_cart(pg_shop.pickup, 1)
    container = app.state.dishka_container
    bus = await container.get(EventBus)
    signals = await container.get(Signals)
    await bus.listen(container)

    class RelaySession(Session):
        pass

    class InterruptedCommitError(Exception):
        pass

    def abort_commit(session):
        assert len(session.dirty) == 1
        (pending,) = session.dirty
        assert isinstance(pending, Outbox)
        assert pending.sent is not None
        raise InterruptedCommitError

    failing_factory = async_sessionmaker(
        pg_shop.sessions.kw["bind"], sync_session_class=RelaySession
    )
    sent = select(Outbox.sent).where(Outbox.ticket == order.id)
    async with signals.watch() as queue:
        event.listen(RelaySession, "before_commit", abort_commit)
        try:
            with pytest.raises(InterruptedCommitError):
                await Relay(failing_factory, bus).flush(order.id)
        finally:
            event.remove(RelaySession, "before_commit", abort_commit)
        async with asyncio.timeout(5):
            first = await queue.get()
        assert first["ticket"] == order.id
        assert first["version"] == order.version
        async with pg_shop.sessions() as observer:
            assert (await observer.execute(sent)).scalar_one() is None

        relay = Relay(pg_shop.sessions, bus)
        await relay.flush(order.id)
        async with asyncio.timeout(5):
            assert await queue.get() == first
        async with pg_shop.sessions() as observer:
            assert (await observer.execute(sent)).scalar_one() is not None

    history, outbox = await pg_shop.events(order.id)
    assert history == outbox == [(1, "created")]
