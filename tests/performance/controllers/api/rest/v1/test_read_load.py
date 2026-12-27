import asyncio
from collections import Counter
from statistics import median, quantiles
from time import perf_counter

import httpx
import pytest

from tests.support.web import address, wait_ready

pytestmark = [pytest.mark.performance, pytest.mark.e2e, pytest.mark.asyncio]


async def test_read_smoke_at_15_requests_per_second(record_property):
    """Report a local baseline without claiming a production latency budget."""
    rate = 15
    count = 5 * rate

    async with httpx.AsyncClient(
        base_url=f"http://{address('CADDY')}/api/v1/", timeout=5, trust_env=False
    ) as client:
        await wait_ready(client)
        start = perf_counter()

        async def sample(index):
            await asyncio.sleep(max(0, start + index / rate - perf_counter()))
            sent = perf_counter()
            response = await client.get("products" if index % 2 else "home")
            return response.status_code, (perf_counter() - sent) * 1000

        async with asyncio.timeout(12):
            async with asyncio.TaskGroup() as group:
                requests = [group.create_task(sample(index)) for index in range(count)]

    results = [request.result() for request in requests]
    counts = Counter(status for status, _ in results)
    samples = [duration for _, duration in results]
    p95 = quantiles(samples, n=100, method="inclusive")[94]
    record_property("target_rps", rate)
    record_property("latency_p50_ms", round(median(samples), 2))
    record_property("latency_p95_ms", round(p95, 2))
    print(  # noqa: T201
        f"local smoke: {count} requests; p50 {median(samples):.2f} ms; p95 {p95:.2f} ms"
    )
    assert counts == {200: count}
