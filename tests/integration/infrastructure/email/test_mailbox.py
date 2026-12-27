import pytest

from vse_po_99.infrastructure.email.mailbox import RedisMailbox

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


async def test_local_email_gateway_delivers_to_redis(redis_client):
    result = await RedisMailbox(redis_client).send(
        sender="shop@example.org",
        to="operator@example.org",
        subject="Login code",
        text="synthetic code",
        idempotency_key="mailbox-test",
    )
    assert result.id == "mailbox-test"
    key = "demo:mail:operator@example.org"
    assert await redis_client.get(key) == "synthetic code"
    assert 0 < await redis_client.ttl(key) <= 300
