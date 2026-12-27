from __future__ import annotations

import os
from dataclasses import dataclass
from ipaddress import IPv4Address
from typing import TYPE_CHECKING
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from dishka import make_async_container
from dishka.integrations.fastapi import FastapiProvider
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from vse_po_99.application.interfaces import SessionSigner, SessionStore
from vse_po_99.config.settings import get_settings

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable


@pytest.fixture
def app():
    from vse_po_99.main import app

    return app


@pytest_asyncio.fixture
async def shop(app):
    from vse_po_99.ioc.di import get_providers

    if os.getenv("VSE_PO_99__POSTGRES__DB") != "vse_po_99_test":
        pytest.skip("requires dedicated vse_po_99_test services")
    assert get_settings().postgres.host == "127.0.0.1"
    assert get_settings().redis.host == get_settings().rabbit.host == "127.0.0.1"
    container = make_async_container(*get_providers(), FastapiProvider())
    old = app.state.dishka_container
    app.state.dishka_container = container
    try:
        async with container() as scope:
            db = await scope.get(AsyncSession)
            store = await scope.get(SessionStore)
            signer = await scope.get(SessionSigner)
            logins = {}
            for role in ("ADMIN", "CHEF", "CUSTOMER"):
                uid = str(uuid4())
                email = uid + "@example.org"
                await db.execute(
                    text("""insert into users
                    (id,email,first_name,last_name,password_hash,is_verified,role)
                 values (:id,:email,'Test','Local','unused',true,:role)"""),
                    {"id": uid, "email": email, "role": role},
                )
                logins[role] = (
                    uid,
                    signer.sign(await store.create(uid, email, "test")),
                )
            await db.commit()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(
                app=app, client=(str(IPv4Address(uuid4().int & 0xFFFFFFFF)), 1234)
            ),
            base_url="https://test/api/v1/",
        ) as c:

            def login(role):
                c.cookies.clear()
                if role:
                    c.cookies.set(get_settings().session.cookie_name, logins[role][1])
                    return logins[role][0]

            yield c, login
    finally:
        app.state.dishka_container = old
        await container.close()


@dataclass(frozen=True)
class PhotoUpload:
    data: bytes
    run: Callable[[str], Awaitable[str | None]]
    denied_keys: set[str]
    received_keys: list[str]


@pytest_asyncio.fixture
async def photo_server(app, monkeypatch):
    from io import BytesIO

    from aiohttp import web
    from PIL import Image

    body = BytesIO()
    Image.new("RGB", (4, 4)).save(body, "PNG")
    denied_keys: set[str] = set()
    received_keys: list[str] = []

    async def put(request):
        data = await request.read()
        assert data[:4] == b"RIFF"
        assert request.content_type == "image/webp"
        key = request.match_info["key"].removeprefix("photos/")
        received_keys.append(key)
        if key in denied_keys:
            return web.Response(
                status=403,
                content_type="application/xml",
                text="<Error><Code>AccessDenied</Code></Error>",
            )
        return web.Response()

    server = web.Application()
    server.router.add_put("/{key:.*}", put)
    runner = web.AppRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    from vse_po_99.config.s3 import S3Config

    monkeypatch.setattr(
        get_settings(),
        "s3",
        S3Config(endpoint_url=f"http://127.0.0.1:{runner.addresses[0][1]}"),
    )
    from vse_po_99.domain.errors import RuleError
    from vse_po_99.infrastructure.tasks.manager import TaskiqTaskManager
    from vse_po_99.infrastructure.tasks.photo import process_photo

    pending = {}

    async def enqueue(self, key, kind, resource_id, author):
        pending[key] = kind, resource_id, author

    async def run_upload(key):
        kind, resource_id, author = pending[key]
        try:
            async with app.state.dishka_container() as scope:
                await process_photo.original_func(
                    key, kind, resource_id, author, dishka_container=scope
                )
        except RuleError as exc:
            return str(exc)
        pending.pop(key)
        return None

    monkeypatch.setattr(TaskiqTaskManager, "process_photo", enqueue)

    try:
        yield PhotoUpload(body.getvalue(), run_upload, denied_keys, received_keys)
    finally:
        await runner.cleanup()


async def publish(c, photo, name, price, **extra):
    body = dict(name=name, slug=uuid4().hex, price=price, **extra)
    pid = (await c.post("admin/products", json=body)).json()["id"]
    r = await c.put(
        f"admin/products/{pid}/photo",
        files={"file": ("a.png", photo.data, "image/png")},
    )
    assert r.status_code == 202, r.text
    assert await photo.run(r.json()["key"]) is None
    r = await c.put(f"admin/products/{pid}", json=dict(body, published=True))
    assert r.status_code == 200, r.text
    return pid
