import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest

from vse_po_99.infrastructure.rate_limiting import rate_limiter
from vse_po_99.infrastructure.rate_limiting.rate_limiter import RedisRateLimiter

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


@pytest.fixture
def clock(monkeypatch):
    clock = SimpleNamespace(seconds=100)
    monkeypatch.setattr(
        rate_limiter, "time", SimpleNamespace(time=lambda: clock.seconds)
    )
    return clock


async def test_window_excludes_exact_left_boundary(redis_client, clock):
    limiter = RedisRateLimiter(redis_client)
    endpoint = uuid4().hex
    ip = "192.0.2.1"
    key = f"req:{endpoint}:{ip}"

    assert not await limiter.is_limited(2, 60, endpoint, ip)
    clock.seconds = 101
    assert not await limiter.is_limited(2, 60, endpoint, ip)
    deadline = await redis_client.pexpiretime(key)
    clock.seconds = 159.999

    assert await limiter.is_limited(2, 60, endpoint, ip)
    assert await redis_client.zcard(key) == 2
    assert await redis_client.pexpiretime(key) == deadline

    clock.seconds = 160
    assert not await limiter.is_limited(2, 60, endpoint, ip)
    assert [
        score for _, score in await redis_client.zrange(key, 0, -1, withscores=True)
    ] == [101_000, 160_000]


async def test_concurrent_same_timestamp_consumes_exact_budget(redis_client, clock):
    endpoint = uuid4().hex
    ip = "192.0.2.1"
    budget = 5
    start = asyncio.Event()
    limiter = RedisRateLimiter(redis_client)

    async def request():
        await start.wait()
        return await limiter.is_limited(budget, 60, endpoint, ip)

    async with asyncio.timeout(5):
        async with asyncio.TaskGroup() as group:
            requests = [group.create_task(request()) for _ in range(32)]
            start.set()

    assert sum(not request.result() for request in requests) == budget
    members = await redis_client.zrange(f"req:{endpoint}:{ip}", 0, -1, withscores=True)
    assert len({name for name, _ in members}) == budget
    assert {score for _, score in members} == {clock.seconds * 1000}


async def test_ip_and_endpoint_have_separate_budget(redis_client, clock):
    limiter = RedisRateLimiter(redis_client)
    endpoint = uuid4().hex

    assert not await limiter.is_limited(1, 60, endpoint, "192.0.2.1")
    assert await limiter.is_limited(1, 60, endpoint, "192.0.2.1")
    assert not await limiter.is_limited(1, 60, endpoint, "192.0.2.2")
    assert not await limiter.is_limited(1, 60, endpoint + ":other", "192.0.2.1")


async def test_idle_key_expires_and_new_request_is_allowed(redis_client, clock):
    limiter = RedisRateLimiter(redis_client)
    endpoint = uuid4().hex
    ip = "192.0.2.1"
    key = f"req:{endpoint}:{ip}"

    assert not await limiter.is_limited(1, 1, endpoint, ip)
    assert 0 < await redis_client.pttl(key) <= 1_000

    async with asyncio.timeout(3):
        # Redis expiry has no asyncio.Event in the client.
        while await redis_client.exists(key):  # noqa: ASYNC110
            await asyncio.sleep(0.02)

    assert await redis_client.pttl(key) == -2
    assert not await limiter.is_limited(1, 1, endpoint, ip)
