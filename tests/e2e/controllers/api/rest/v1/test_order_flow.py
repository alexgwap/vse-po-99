from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

import httpx
import pytest
from PIL import Image

from tests.support.web import (
    address,
    redis_client,
    register_verified,
    sign_in,
    wait_ready,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

pytestmark = [pytest.mark.e2e, pytest.mark.asyncio]
ROOT = Path(__file__).resolve().parents[6]
PASSWORD = "Synthetic-N2j3!wolf"  # noqa: S105


def compose(*args: str, stdin: str | None = None) -> str:
    project = os.getenv("VSE99_E2E_PROJECT", "")
    assert project.startswith("vse99e2e")
    assert project.removeprefix("vse99e2e").isdigit()
    docker = shutil.which("docker")
    assert docker is not None
    result = subprocess.run(  # noqa: S603
        [
            docker,
            "compose",
            "--env-file",
            "/dev/null",
            "-p",
            project,
            "-f",
            "docker-compose.test.yml",
            "-f",
            "docker-compose.e2e.yml",
            *args,
        ],
        cwd=ROOT,
        input=stdin,
        text=True,
        capture_output=True,
        check=True,
        timeout=15,
    )
    return result.stdout


def postgres_query(*args: str, sql: str) -> str:
    return compose(
        "exec",
        "-T",
        "pg",
        "psql",
        "-XAt",
        "-U",
        "postgres",
        "-d",
        "vse_po_99_test",
        "-v",
        "ON_ERROR_STOP=1",
        *args,
        stdin=sql,
    )


def bootstrap_admin(email: str):
    result = postgres_query(
        "-v", f"email={email}", sql=(ROOT / "scripts" / "first_admin.sql").read_text()
    )
    assert "INSERT 0 1" in result


def outbox_counts(oid: str) -> str:
    return postgres_query(
        "-v",
        f"ticket={oid}",
        sql="SELECT count(*), count(sent) FROM outbox WHERE ticket = :'ticket'::uuid;",
    ).strip()


@asynccontextmanager
async def paused_service(service: str):
    await asyncio.to_thread(compose, "pause", service)
    try:
        yield
    finally:
        await asyncio.to_thread(compose, "unpause", service)


async def check_photo_retry(admin, redis, pid, image, old_key):
    log_message = "Task process_photo failed. Retrying"

    async def retries_announced() -> int:
        logs = await asyncio.to_thread(compose, "logs", "--no-color", "worker")
        return logs.count(log_message)

    attempts = await retries_announced()
    url = f"staff/products/{pid}"
    async with paused_service("moto"):
        response = await admin.put(
            f"admin/products/{pid}/photo",
            files={"file": ("sample.png", image, "image/png")},
        )
        assert response.status_code == 202
        key = response.json()["key"]
        async with asyncio.timeout(25):
            while await retries_announced() <= attempts:  # noqa: ASYNC110
                await asyncio.sleep(0.25)
        assert (await admin.get(url)).json()["photo"].endswith("/" + old_key)
        assert await redis.exists(f"photo:pending:{key}")

    async with asyncio.timeout(15):
        while await redis.exists(f"photo:pending:{key}"):  # noqa: ASYNC110
            await asyncio.sleep(0.25)
    assert (await admin.get(url)).json()["photo"].endswith("/" + key)


async def check_outbox_recovery(guest: httpx.AsyncClient, pid: str):
    assert (await guest.put(f"cart/{pid}", json={"quantity": 1})).status_code == 200
    headers = {"Idempotency-Key": uuid4().hex}
    body = {
        "name": "Recovery Test",
        "phone": "+70000000000",
        "method": "pickup",
        "payment": "terminal",
        "consent": True,
    }
    async with paused_service("rabbit"):
        response = await guest.post("orders", headers=headers, json=body)
        assert response.status_code == 200, response.text
        oid = response.json()["id"]
        assert await asyncio.to_thread(outbox_counts, oid) == "1|0"
        replay = await guest.post("orders", headers=headers, json=body)
        assert replay.status_code == 200
        assert replay.json()["id"] == oid

    async with asyncio.timeout(80):
        while await asyncio.to_thread(outbox_counts, oid) != "1|1":  # noqa: ASYNC110
            # The scheduler picks the row up on its normal cron tick.
            await asyncio.sleep(1)


async def sse_event(lines: AsyncIterator[str], expected: str) -> dict:
    kind = None
    data = []
    async with asyncio.timeout(8):
        async for line in lines:
            if line.startswith("event:"):
                kind = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data.append(line.removeprefix("data:").strip())
            elif not line:
                if kind == expected:
                    return json.loads("\n".join(data))
                kind = None
                data.clear()
    pytest.fail(f"SSE closed before {expected!r}")


async def test_real_worker_mail_photo_and_order_fanout():
    caddy_url = f"http://{address('CADDY')}/api/v1/"
    secondary_url = f"http://{address('SECOND')}/api/v1/"
    email = f"owner-{uuid4().hex}@example.org"

    async with (
        redis_client() as redis,
        httpx.AsyncClient(base_url=caddy_url, timeout=8, trust_env=False) as admin,
        httpx.AsyncClient(base_url=secondary_url, timeout=8, trust_env=False) as other,
        httpx.AsyncClient(base_url=caddy_url, timeout=8, trust_env=False) as guest,
    ):
        await wait_ready(admin)
        await wait_ready(other)
        await register_verified(admin, redis, email, PASSWORD)
        bootstrap_admin(email)
        await sign_in(admin, redis, email, PASSWORD)
        assert (await admin.get("admin/users")).status_code == 200
        other.cookies.update(admin.cookies)

        slug = f"roll-{uuid4().hex}"
        body = {"name": "E2E ролл", "slug": slug, "price": "99.50"}
        r = await admin.post("admin/products", json=body)
        assert r.status_code == 200, r.text
        pid = r.json()["id"]
        picture = BytesIO()
        Image.new("RGB", (4, 4), "red").save(picture, "PNG")
        r = await admin.put(
            f"admin/products/{pid}/photo",
            files={"file": ("sample.png", picture.getvalue(), "image/png")},
        )
        assert r.status_code == 202, r.text
        key = r.json()["key"]
        async with asyncio.timeout(15):
            while True:
                detail = (await admin.get(f"staff/products/{pid}")).json()
                if detail["photo"] == f"http://media.example.org/{key}":
                    break
                await asyncio.sleep(0.2)
        assert (
            await admin.put(f"admin/products/{pid}", json=body | {"published": True})
        ).status_code == 200
        assert (await guest.get(f"products/{slug}")).json()["price"] == "99.50"
        async with httpx.AsyncClient(timeout=8, trust_env=False) as media:
            uploaded = await media.get(f"http://{address('S3')}/photos/{key}")
            assert uploaded.status_code == 200
            assert uploaded.headers["Content-Type"] == "image/webp"
            assert uploaded.content[:4] == b"RIFF"
            assert uploaded.content[8:12] == b"WEBP"

        await check_photo_retry(admin, redis, pid, picture.getvalue(), key)
        assert (await guest.put(f"cart/{pid}", json={"quantity": 1})).status_code == 200
        async with (
            admin.stream("GET", "events") as proxied,
            other.stream("GET", "events") as secondary,
        ):
            assert proxied.status_code == secondary.status_code == 200
            assert proxied.headers["content-type"].startswith("text/event-stream")
            proxied_lines, secondary_lines = (
                proxied.aiter_lines(),
                secondary.aiter_lines(),
            )
            await sse_event(proxied_lines, "sync")
            await sse_event(secondary_lines, "sync")
            r = await guest.post(
                "orders",
                headers={"Idempotency-Key": uuid4().hex},
                json={
                    "name": "Test Customer",
                    "phone": "80000000000",
                    "method": "pickup",
                    "payment": "terminal",
                    "consent": True,
                },
            )
            assert r.status_code == 200, r.text
            oid = r.json()["id"]
            assert r.json()["total"] == "99.50"
            proxied_event = await sse_event(proxied_lines, "order")
            secondary_event = await sse_event(secondary_lines, "order")
            assert proxied_event == secondary_event
            assert proxied_event["ticket"] == oid
            assert proxied_event["version"] == 1
            assert proxied_event["action"] == "created"

        assert (await other.get(f"staff/orders/{oid}")).json()[
            "phone"
        ] == "+70000000000"
        assert (await guest.get(f"orders/{oid}")).json()["status"] == "pending"
        assert (await admin.get("admin/report")).json()["orders"] == 0
        await check_outbox_recovery(guest, pid)
        assert (await admin.post("auth/logout")).status_code == 204
        assert (await other.get("events")).status_code == 401
