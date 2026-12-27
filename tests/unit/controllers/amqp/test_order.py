from uuid import uuid4

import pytest

from vse_po_99.controllers.amqp.order import receive
from vse_po_99.infrastructure.events import Signals

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]


@pytest.fixture
def payload():
    return {
        "schema": 1,
        "id": str(uuid4()),
        "ticket": str(uuid4()),
        "version": 1,
        "action": "created",
    }


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("id", None),
        ("ticket", "bad"),
        ("version", 0),
        ("action", "unknown"),
        ("schema", 2),
    ],
)
async def test_invalid_broker_payload_does_not_reach_sse(payload, key, value):
    signals = Signals()
    async with signals.watch() as events:
        await receive(payload | {key: value}, signals)
        assert events.empty()


async def test_valid_broker_payload_preserves_wire_format(payload):
    signals = Signals()
    async with signals.watch() as events:
        await receive(payload, signals)
        assert events.get_nowait() == payload
