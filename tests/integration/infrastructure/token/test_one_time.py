import asyncio
from uuid import uuid4

import pytest

from vse_po_99.infrastructure.token.one_time import RedisEmailLinkTokenStore

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


async def test_reissued_link_revokes_predecessor_and_consumes_only_once(redis_client):
    user = str(uuid4())
    links = RedisEmailLinkTokenStore(redis_client, f"verify:{uuid4().hex}", ttl=60)
    old = await links.create(user)
    new = await links.create(user)
    assert await links.peek(old) is None
    assert await links.peek(new) == user

    async with asyncio.timeout(5):
        async with asyncio.TaskGroup() as group:
            attempts = [group.create_task(links.consume(new)) for _ in range(2)]
    assert sum(attempt.result() == user for attempt in attempts) == 1
    assert await links.peek(new) is None
