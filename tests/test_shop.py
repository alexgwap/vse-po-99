import os
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.http import publish
from vse_po_99.application.interfaces import SessionSigner, SessionStore
from vse_po_99.config.settings import get_settings

pytestmark = pytest.mark.service


@pytest.mark.asyncio
async def test_roles_and_revocation(shop):
    c, login = shop
    uid = login("CHEF")
    assert (await c.get("admin/users")).status_code == 403
    login("ADMIN")
    assert (
        await c.put(
            f"admin/users/{uid}",
            json={"role": "CUSTOMER", "blocked": True, "reason": "test"},
        )
    ).status_code == 200
    login("CHEF")
    assert (await c.get("users/me")).status_code == 401


@pytest.mark.asyncio
async def test_admin_edits_account_profile(shop):
    c, login = shop
    uid = login("CUSTOMER")
    path = f"admin/users/{uid}"
    assert (await c.patch(path, json={"first_name": "Анна"})).status_code == 403
    assert (await c.get("users/me")).json()["first_name"] == "Test"

    admin_id = login("ADMIN")
    profile = {"first_name": "Анна", "last_name": "Иванова", "phone": "89001234567"}
    response = await c.patch(path, json=profile)
    assert response.status_code == 200, response.text
    assert response.json() == {
        **profile,
        "phone": "+79001234567",
        "id": uid,
        "email": f"{uid}@example.org",
        "role": "CUSTOMER",
        "blocked": False,
        "is_verified": True,
    }

    login("CUSTOMER")
    assert (await c.get("users/me")).json()["first_name"] == "Анна"
    login("ADMIN")
    assert (await c.patch(path, json={"email": "invalid"})).status_code == 422
    assert (
        await c.patch(f"admin/users/{uuid4()}", json={"last_name": "Петрова"})
    ).status_code == 404
    assert (
        await c.patch(
            path, json={"email": f"{admin_id}@example.org", "last_name": "Петрова"}
        )
    ).status_code == 409
    new_email = f"new-{uid}@example.org"
    response = await c.patch(path, json={"email": new_email})
    assert response.status_code == 200, response.text
    assert response.json()["email"] == new_email
    assert response.json()["last_name"] == "Иванова"
    assert response.json()["is_verified"] is True
    audit = (await c.get("admin/audit")).json()
    assert any(
        row["target"] == f"user/{uid}"
        and row["change"] == {"profile_fields": ["email"]}
        for row in audit
    )
    login("CUSTOMER")
    assert (await c.get("users/me")).status_code == 401


@pytest.mark.asyncio
async def test_catalog(shop):
    c, login = shop
    login("ADMIN")
    slug = uuid4().hex
    for i in [3, 1, 2]:
        body = {"name": slug + str(i), "slug": slug + str(i), "price": i * 100}
        r = await c.post("admin/products", json=body)
        assert r.status_code == 200, r.text
        pid = r.json()["id"]
        assert (
            await c.put(f"admin/products/{pid}", json={**body, "published": True})
        ).status_code == 422
    login(None)
    assert (await c.get("products", params={"q": slug})).json()["total"] == 0
    assert (await c.get("products?limit=101")).status_code == 422


@pytest.mark.asyncio
async def test_public_price_order(shop, photo_server):
    c, login = shop
    login("ADMIN")
    name = uuid4().hex
    ids = [await publish(c, photo_server, name, p) for p in (300, 100, 100)]
    login(None)
    page = (await c.get("products", params={"q": name})).json()
    assert [item["id"] for item in page["items"]] == [ids[1], ids[2], ids[0]]


@pytest.mark.asyncio
async def test_settings_sections_and_basket(shop, photo_server):
    c, login = shop
    login("ADMIN")
    home = (await c.get("home")).json()
    assert home["conditions"]["minimum"] == "700"
    pid = await publish(c, photo_server, "Кранч", 399)
    r = await c.post(
        "admin/content",
        json={
            "kind": "collection",
            "slug": uuid4().hex,
            "title": "Соусы",
            "upsell": True,
            "products": [pid],
        },
    )
    assert r.status_code == 200, r.text
    section = r.json()["id"]
    login(None)
    assert (await c.get("products", params={"sections": section})).json()["total"] == 1
    assert (await c.get("cart")).json()["total"] == "0"
    assert (await c.put(f"cart/{pid}", json={"quantity": 2})).json()[
        "total"
    ] == "798.00"
    assert (await c.put(f"favorites/{pid}")).status_code == 200
    guest = dict(c.cookies)
    login("CUSTOMER")
    c.cookies.update(guest)
    for _ in range(2):
        assert (await c.get("cart")).json()["total"] == "798.00"
        assert (await c.get("favorites")).json()["items"][0]["id"] == pid


@pytest.mark.asyncio
async def test_order_lifecycle(shop, photo_server):
    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 400)
    login(None)
    await c.put(f"cart/{pid}", json={"quantity": 2})
    guest = dict(c.cookies)
    headers = {"Idempotency-Key": uuid4().hex}
    body = {
        "phone": "+70000000000",
        "name": "Тест",
        "method": "delivery",
        "address": {"street": "Пример", "house": "1"},
        "payment": "cash",
        "cash": 1000,
        "consent": True,
    }
    r = await c.post("orders", json=body, headers=headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["total"] is None
    oid = data["id"]
    assert (await c.post("orders", json=body, headers=headers)).json()["id"] == oid
    login(None)
    assert (await c.get("orders/" + oid)).status_code == 404
    login("CUSTOMER")
    path = "staff/orders/" + oid + "/"
    assert (await c.post(path + "claim", json={"version": 1})).status_code == 403
    login("CHEF")
    for version, (action, params) in enumerate(
        [
            ("claim", {}),
            ("confirm", {"tariff": "8", "agreed": True}),
            ("cook", {}),
            ("ready", {}),
            ("dispatch", {}),
            ("complete", {"paid": True, "actual": "terminal"}),
        ],
        1,
    ):
        r = await c.post(path + action, json={"version": version, **params})
        assert r.status_code == 200, r.text
        assert r.json()["version"] == version + 1
        assert (
            await c.post(path + action, json={"version": version, **params})
        ).status_code == 409
    login(None)
    c.cookies.update(guest)
    result = (await c.get("orders/" + oid)).json()
    assert result["total"] == "1000.00"
    assert result["status"] == "completed"
    assert "operator" not in result


@pytest.mark.asyncio
async def test_outbox_fanout(app, shop, photo_server):
    from vse_po_99.infrastructure.events import EventBus, Signals

    c, login = shop
    container = app.state.dishka_container
    bus = await container.get(EventBus)
    signals = await container.get(Signals)
    await bus.listen(container)
    login("ADMIN")
    pid = await publish(c, photo_server, "Доставка", 800)
    login(None)
    await c.put(f"cart/{pid}", json={"quantity": 1})
    async with signals.watch() as queue:
        r = await c.post(
            "orders",
            json={
                "name": "Test",
                "phone": "+70000000000",
                "payment": "terminal",
                "method": "pickup",
                "consent": True,
            },
            headers={"Idempotency-Key": uuid4().hex},
        )
        import asyncio

        msg = await asyncio.wait_for(queue.get(), 3)
        assert msg["ticket"] == r.json()["id"]
        assert msg["action"] == "created"


@pytest.mark.asyncio
async def test_phone_pickup_queue_and_report(shop, photo_server):
    c, login = shop
    login("ADMIN")
    part = await publish(c, photo_server, "Ролл", 100)
    pid = await publish(
        c,
        photo_server,
        "Филадельфия",
        500,
        kind="BUNDLE",
        parts=[{"id": part, "quantity": 3}],
    )
    login("CHEF")
    r = await c.post(
        "staff/orders",
        headers={"Idempotency-Key": uuid4().hex},
        json={
            "name": "Test",
            "phone": "+70000000000",
            "payment": "terminal",
            "method": "pickup",
            "consent": True,
            "items": [{"id": pid, "quantity": 2}],
        },
    )
    oid = r.json()["id"]
    path = f"staff/orders/{oid}/"
    assert (
        await c.post(path + "confirm", json={"agreed": True, "version": 1})
    ).status_code == 200
    params = {"number": r.json()["number"]}
    dishes = (await c.get("staff/queues/kitchen", params=params)).json()["items"]
    assert len(dishes) == 1
    assert "phone" not in dishes[0]
    assert dishes[0]["items"][0]["parts"][0]["quantity"] == 6
    assert (await c.get("staff/queues/delivery", params=params)).json()["total"] == 0
    for v, a in [(2, "cook"), (3, "ready")]:
        assert (await c.post(path + a, json={"version": v})).status_code == 200
    assert (
        await c.post(
            path + "issue", json={"version": 4, "paid": True, "actual": "cash"}
        )
    ).status_code == 200
    assert (await c.get("admin/report")).status_code == 403
    login("ADMIN")
    report = (await c.get("admin/report")).json()
    assert Decimal(report["revenue"]) >= Decimal(1000)
    assert (
        next(item for item in report["products"] if item["product"] == pid)["units"]
        == 2
    )
    assert not any(item["product"] == part for item in report["products"])


@pytest.mark.asyncio
async def test_events_require_fresh_staff_and_safe_inputs(shop):
    c, login = shop
    login("CUSTOMER")
    assert (await c.get("events")).status_code == 403
    r = await c.post("auth/login", json={"email": "bad", "password": "do-not-return"})
    assert "do-not-return" not in r.text
    r = await c.post("orders", headers={"Origin": "https://other.invalid"})
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_role_constraint_and_immutable_audit(app, shop):
    from sqlalchemy.exc import DBAPIError

    _c, login = shop
    uid = login("ADMIN")
    async with app.state.dishka_container() as scope:
        db = await scope.get(AsyncSession)
        with pytest.raises(DBAPIError):
            await db.execute(
                text("update users set role='OTHER' where id=:uid"), {"uid": uid}
            )
        await db.rollback()
        with pytest.raises(DBAPIError):
            await db.execute(text("delete from audit where false"))


@pytest.mark.asyncio
async def test_profile_contacts_and_registration(shop):
    c, login = shop
    login("CUSTOMER")
    assert (
        await c.put("me/contact", json={"phone": "+70000000000"})
    ).status_code == 200
    assert (await c.get("me/contact")).json()["phone"] == "+70000000000"
    assert (await c.post("me/email/verify", json={"code": "123456"})).status_code == 422
    login(None)
    assert (
        await c.post(
            "auth/register",
            json={
                "role": "ADMIN",
                "first_name": "Example",
                "last_name": "Example",
                "email": "example@example.org",
                "password": "short",
            },
        )
    ).status_code == 422


@pytest.mark.asyncio
async def test_two_factor_merges_on_login_and_rejects_reuse(app, shop, photo_server):
    from vse_po_99.application.interfaces import LoginChallengeStore

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 310)
    uid = login("CUSTOMER")
    login(None)
    await c.put(f"cart/{pid}", json={"quantity": 2})
    async with app.state.dishka_container() as scope:
        challenges = await scope.get(LoginChallengeStore)
        token, code = await challenges.create(uid, uid + "@example.org", "unused")
    payload = {"login_token": token, "code": code}
    url = "auth/2fa/verify"
    assert (await c.post(url, json=payload)).status_code == 204
    session = c.cookies.get(get_settings().session.cookie_name)
    c.cookies.clear()
    c.cookies.set(get_settings().session.cookie_name, session)
    assert (await c.get("cart")).json()["total"] == "620.00"
    assert (await c.post(url, json=payload)).status_code >= 400


@pytest.mark.asyncio
async def test_racing_claims(shop, photo_server):
    import asyncio

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Тест", 710)
    login(None)
    await c.put(f"cart/{pid}", json={"quantity": 1})
    r = await c.post(
        "orders",
        json={
            "name": "Test",
            "phone": "+70000000000",
            "payment": "terminal",
            "method": "pickup",
            "consent": True,
        },
        headers={"Idempotency-Key": uuid4().hex},
    )
    login("CHEF")

    async def claim():
        return await c.post(
            "staff/orders/" + r.json()["id"] + "/claim", json={"version": 1}
        )

    async with asyncio.TaskGroup() as group:
        actions = [group.create_task(claim()) for _ in range(2)]
    assert sorted(t.result().status_code for t in actions) == [200, 409]


@pytest.mark.asyncio
async def test_demo_seed_only_in_local_db(app, shop, photo_server, tmp_path):
    from vse_po_99.demo import DEMO, seed

    c, login = shop
    uid = login("ADMIN")
    for slug in DEMO:
        (tmp_path / (slug + ".jpg")).write_bytes(photo_server.data)
    async with app.state.dishka_container() as scope:
        await seed(scope, uid, tmp_path)
        await seed(scope, uid, tmp_path)
    login(None)
    page = (await c.get("products?q=демонстрационная")).json()
    assert page["total"] == len(DEMO)
    assert any(p["kind"] == "BUNDLE" for p in page["items"])


@pytest.mark.asyncio
async def test_edit_snapshot_repeat_and_stop(shop, photo_server):
    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 500)
    other = await publish(c, photo_server, "Имбирь", 50)
    login("CUSTOMER")
    await c.put(f"cart/{pid}", json={"quantity": 2})
    body = {
        "name": "Test",
        "phone": "+70000000000",
        "payment": "terminal",
        "method": "pickup",
        "consent": True,
    }
    r = await c.post("orders", json=body, headers={"Idempotency-Key": uuid4().hex})
    oid = r.json()["id"]
    login("ADMIN")
    slug = (await c.get("products/" + pid)).json()["slug"]
    await c.put(
        "admin/products/" + pid,
        json={"slug": slug, "name": "Ролл", "price": 600, "published": True},
    )
    login("CHEF")
    cmd = {
        "order": body
        | {"items": [{"id": pid, "quantity": 1}, {"id": other, "quantity": 1}]},
        "reason": "call",
        "agreed": True,
        "version": 1,
    }
    r = await c.post(f"staff/orders/{oid}/edit", json=cmd)
    assert r.json()["total"] == "550.00", r.text
    await c.put(f"staff/products/{other}/availability?available=false")
    login("CUSTOMER")
    r = await c.post(f"orders/{oid}/repeat")
    assert r.json()["cart"]["total"] == "600.00", r.text
    assert len(r.json()["changes"]) == 2
    assert (await c.get(f"orders/{oid}")).json()["total"] == "550.00"


@pytest.mark.asyncio
async def test_separate_counters_and_popularity(shop):
    c, login = shop
    login("CHEF")
    r = await c.get("staff/counts")
    assert r.status_code == 200
    assert "new" in r.json()
    assert (await c.get("products?sort=popular")).status_code == 200


@pytest.mark.asyncio
async def test_settings_preview_preorder_and_old_terms(shop, photo_server):
    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 900)
    initial = (await c.get("home")).json()["conditions"]
    closed = initial | {"closed": True, "tariffs": {"8": 400}}
    result = await c.put("admin/settings?preview=true", json=closed)
    assert result.status_code == 200, result.text
    assert (await c.get("home")).json()["conditions"] == initial
    login("CUSTOMER")
    await c.put(f"cart/{pid}", json={"quantity": 1})
    address = (
        await c.post(
            "addresses", json={"street": "Пример", "house": "3", "preferred": True}
        )
    ).json()[0]
    body = {
        "name": "Test",
        "phone": "+70000000000",
        "payment": "terminal",
        "method": "delivery",
        "consent": True,
        "address_id": address["id"],
    }

    async def checkout():
        return await c.post(
            "orders", json=body, headers={"Idempotency-Key": uuid4().hex}
        )

    r = await checkout()
    assert r.status_code == 200, r.text
    oid = r.json()["id"]
    login("ADMIN")
    assert (await c.put("admin/settings", json=closed)).status_code == 200
    try:
        login("CUSTOMER")
        await c.put(f"cart/{pid}", json={"quantity": 1})
        assert (await checkout()).status_code == 409
        login("CHEF")
        await c.post(f"staff/orders/{oid}/claim", json={"version": 1})
        r = await c.post(
            f"staff/orders/{oid}/confirm",
            json={"version": 2, "agreed": True, "tariff": "8"},
        )
        assert r.json()["fee"] == "200.00", r.text
    finally:
        login("ADMIN")
        await c.put("admin/settings", json=initial)


def test_openapi_product_and_order_schemas(app):
    paths = app.openapi()["paths"]
    for path in (
        "/products",
        "/orders/{oid}",
        "/cart",
        "/staff/queues/{screen}",
        "/admin/report",
    ):
        assert paths["/api/v1" + path]["get"]["responses"]["200"]["content"][
            "application/json"
        ]["schema"]


@pytest.mark.asyncio
async def test_sse_revokes_at_next_event(app, shop):
    from starlette.requests import Request

    from vse_po_99.controllers.api.rest.v1.routers.events import updates
    from vse_po_99.infrastructure.events import Signals

    c, login = shop
    uid = login("CHEF")
    session = get_settings().session.cookie_name
    cookie = (session + "=" + c.cookies.get(session)).encode()
    request = Request({"type": "http", "headers": [(b"cookie", cookie)], "app": app})
    stream = (await updates(request)).body_iterator
    assert (await anext(stream)).startswith("event: sync")
    login("ADMIN")
    assert (
        await c.put(
            f"admin/users/{uid}",
            json={"role": "CUSTOMER", "blocked": False, "reason": "change"},
        )
    ).status_code == 200
    (await app.state.dishka_container.get(Signals)).notify({"id": "synthetic"})
    with pytest.raises(StopAsyncIteration):
        await anext(stream)


@pytest.mark.asyncio
async def test_outbox_recovery(app, shop, photo_server):
    from vse_po_99.infrastructure.events import EventBus, Relay

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 500)
    login(None)
    await c.put(f"cart/{pid}", json={"quantity": 1})
    r = await c.post(
        "orders",
        headers={"Idempotency-Key": uuid4().hex},
        json={
            "name": "Test",
            "phone": "+70000000000",
            "payment": "terminal",
            "method": "pickup",
            "consent": True,
        },
    )
    oid = r.json()["id"]
    container = app.state.dishka_container
    async with container() as scope:
        db = await scope.get(AsyncSession)
        stmt = text("select count(*) from outbox where ticket=:oid and sent is null")
        assert await db.scalar(stmt, {"oid": oid}) == 1
        await (await container.get(EventBus)).listen(container)
        relay = await scope.get(Relay)
        await relay.flush(oid)
        await relay.flush(oid)
        assert await db.scalar(stmt, {"oid": oid}) == 0


@pytest.mark.asyncio
async def test_password_change_invalidates_old_password_and_reset_link(app, shop):
    from vse_po_99.application.interfaces import (
        PasswordHasher,
        PasswordResetTokenStore,
    )

    c, login = shop
    uid = login("CUSTOMER")
    original = "aB4!" + uuid4().hex
    async with app.state.dishka_container() as scope:
        db = await scope.get(AsyncSession)
        hashed = await (await scope.get(PasswordHasher)).hash(original)
        await db.execute(
            text("update users set password_hash=:hashed where id=:uid"),
            {"uid": uid, "hashed": hashed},
        )
        await db.commit()
        reset = await scope.get(PasswordResetTokenStore)
        link = await reset.create_if_allowed(uid)
        store = await scope.get(SessionStore)
        signer = await scope.get(SessionSigner)
        other_session = await store.create(uid, uid + "@example.org", "other-browser")
        other_cookie = signer.sign(other_session)
    assert (await c.get("users/me")).status_code == 200

    async def change():
        return await c.post(
            "auth/password/change",
            json={"current_password": original, "new_password": "cD5!" + uuid4().hex},
        )

    assert (await change()).status_code == 204
    assert (await c.get("users/me")).status_code == 200
    assert await store.get(other_session) is not None
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url=c.base_url,
        cookies={get_settings().session.cookie_name: other_cookie},
    ) as other:
        assert (await other.get("users/me")).status_code == 401
    assert (await change()).status_code >= 400
    assert await reset.peek(link) is None


@pytest.mark.asyncio
async def test_db_rejects_empty_published_bundle(app, shop, photo_server):
    from sqlalchemy.exc import IntegrityError

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 500)
    async with app.state.dishka_container() as scope:
        db = await scope.get(AsyncSession)
        await db.execute(
            text("update products set kind='BUNDLE' where id=:pid"), {"pid": pid}
        )
        with pytest.raises(IntegrityError):
            await db.execute(text("set constraints all immediate"))


@pytest.mark.asyncio
async def test_checkout_retry_preserves_new_cart(shop, photo_server):
    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 800)
    login(None)
    await c.put(f"cart/{pid}", json={"quantity": 1})
    headers = {"Idempotency-Key": uuid4().hex}
    body = {
        "name": "Test",
        "phone": "+70000000000",
        "payment": "terminal",
        "method": "pickup",
        "consent": True,
    }
    first = await c.post("orders", headers=headers, json=body)
    assert first.status_code == 200
    await c.put(f"cart/{pid}", json={"quantity": 3})
    replay = await c.post("orders", headers=headers, json=body)
    assert replay.status_code == 200
    assert replay.json()["id"] == first.json()["id"]
    assert (await c.get("cart")).json()["total"] == "2400.00"


@pytest.mark.asyncio
async def test_blocked_account_cannot_redeem_new_login_challenge(app, shop):
    from vse_po_99.application.errors import LoginChallengeExpiredError
    from vse_po_99.application.interactors.auth import Verify2faInteractor
    from vse_po_99.application.interfaces import LoginChallengeStore

    c, login = shop
    uid = login("CUSTOMER")
    login("ADMIN")
    assert (
        await c.put(
            f"admin/users/{uid}",
            json={"role": "CUSTOMER", "blocked": True, "reason": "test"},
        )
    ).status_code == 200
    async with app.state.dishka_container() as scope:
        challenges = await scope.get(LoginChallengeStore)
        token, code = await challenges.create(uid, uid + "@example.org", "unused")
        verify = await scope.get(Verify2faInteractor)
        with pytest.raises(LoginChallengeExpiredError):
            await verify(token, code, "local")


@pytest.mark.asyncio
async def test_staff_defaults_and_notification_preferences(shop):
    c, login = shop
    login("CHEF")
    assert (await c.get("me/preferences")).json()["workspace"] == "kitchen"
    choice = {
        "workspace": "operator",
        "notifications": ["created", "ready"],
        "sound": True,
    }
    assert (await c.put("me/preferences", json=choice)).json() == choice
    assert (await c.get("me/preferences")).json() == choice
    login("CUSTOMER")
    assert (await c.get("me/preferences")).status_code == 403


@pytest.mark.asyncio
async def test_agreed_time_and_batch_dispatch(shop, photo_server):
    from datetime import UTC, datetime, timedelta

    from vse_po_99.domain.restaurant import TYUMEN

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 900)
    login("CHEF")
    desired = (datetime.now(TYUMEN) + timedelta(days=1)).replace(
        hour=18, minute=0, second=0, microsecond=0
    )
    agreed = desired + timedelta(hours=1)
    body = {
        "name": "Test",
        "phone": "+70000000000",
        "payment": "terminal",
        "method": "delivery",
        "consent": True,
        "address": {"street": "Пример", "house": "3"},
        "desired": desired.isoformat(),
        "items": [{"id": pid, "quantity": 1}],
    }
    r = await c.post(
        "staff/orders", json=body, headers={"Idempotency-Key": uuid4().hex}
    )
    assert r.status_code == 200, r.text
    assert r.json()["history"][0]["details"]["snapshot"]["desired"] == (
        desired.astimezone(UTC).isoformat()
    )
    oid = r.json()["id"]
    path = f"staff/orders/{oid}/"
    r = await c.post(
        path + "confirm",
        json={
            "version": 1,
            "agreed": True,
            "tariff": "8",
            "receive_at": agreed.isoformat(),
        },
    )
    assert r.status_code == 200, r.text
    confirmed_time = datetime.fromisoformat(r.json()["desired"])
    assert confirmed_time == agreed
    assert confirmed_time.utcoffset() == timedelta(0)
    assert (await c.post(path + "cook", json={"version": 2})).status_code == 200
    assert (
        await c.post(path + "cancel", json={"version": 3, "reason": "test"})
    ).status_code == 409
    await c.post(path + "ready", json={"version": 3})
    r = await c.post(
        "staff/dispatch", json=[{"id": oid, "version": 3}, {"id": oid, "version": 4}]
    )
    assert r.json() == [
        {"id": oid, "error": "stale_version"},
        {"id": oid, "version": 5},
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("resolution", ["scheduled", "asap", "keep_time", "unchanged"])
async def test_confirm_receiving_time(app, shop, photo_server, resolution):
    from datetime import UTC, datetime, timedelta

    from vse_po_99.domain.restaurant import TYUMEN

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 900)
    author = login("CHEF")
    now = datetime.now(TYUMEN)
    scheduled = (now + timedelta(days=1)).replace(
        hour=18, minute=0, second=0, microsecond=0
    )
    created = await c.post(
        "staff/orders",
        headers={"Idempotency-Key": uuid4().hex},
        json={
            "name": "Test",
            "phone": "+70000000000",
            "payment": "terminal",
            "method": "pickup",
            "consent": True,
            "desired": scheduled.isoformat() if resolution != "unchanged" else None,
            "items": [{"id": pid, "quantity": 1}],
        },
    )
    assert created.status_code == 200, created.text
    oid = created.json()["id"]
    path = f"staff/orders/{oid}"
    command = {"version": 1, "agreed": True}
    old_time = None
    receive_at = None
    if resolution == "keep_time":
        old_time = receive_at = scheduled
    elif resolution != "unchanged":
        old_time = now - timedelta(days=1)
        async with app.state.dishka_container() as scope:
            db = await scope.get(AsyncSession)
            await db.execute(
                text("UPDATE orders SET desired = :desired WHERE id = :id"),
                {"desired": old_time, "id": oid},
            )
            await db.commit()
        rejected = await c.post(path + "/confirm", json=command)
        assert rejected.status_code == 409, rejected.text
        assert rejected.json()["detail"] == "preorder_time_expired"
        pending = (await c.get(path)).json()
        assert pending["status"] == "pending"
        assert pending["version"] == 1
        assert [event["action"] for event in pending["history"]] == ["created"]
        conflicting = await c.post(
            path + "/confirm",
            json=command
            | {"as_soon_as_possible": True, "receive_at": scheduled.isoformat()},
        )
        assert conflicting.status_code == 422, conflicting.text
        assert conflicting.json()["detail"] == "conflicting_receive_time"
        if resolution == "scheduled":
            receive_at = scheduled
            command["receive_at"] = scheduled.isoformat()
        else:
            command["as_soon_as_possible"] = True

    response = await c.post(path + "/confirm", json=command)
    assert response.status_code == 200, response.text
    confirmed = response.json()
    assert confirmed["status"] == "confirmed"
    assert confirmed["version"] == 2
    assert confirmed["preorder"] is (receive_at is not None)
    desired = confirmed["desired"]
    assert (datetime.fromisoformat(desired) if desired else None) == receive_at
    event = confirmed["history"][-1]
    assert event["action"] == "confirm"
    assert event["author"] == author
    details = event["details"]
    assert details["as_soon_as_possible"] is (resolution == "asap")
    for field, expected in (("previous_time", old_time), ("receive_at", receive_at)):
        value = details[field]
        assert value == (expected.astimezone(UTC).isoformat() if expected else None)


@pytest.mark.asyncio
async def test_staff_reads_draft_recipe_and_admin_audit(shop, photo_server):
    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 430)
    body = {
        "name": "Тест",
        "kind": "BUNDLE",
        "slug": uuid4().hex,
        "price": 650,
        "parts": [{"id": pid, "quantity": 2}],
    }
    bid = (await c.post("admin/products", json=body)).json()["id"]
    login("CHEF")
    r = await c.get("staff/products/" + bid)
    assert r.status_code == 200
    assert r.json()["parts"][0]["id"] == pid
    r = await c.put(f"staff/products/{pid}/availability?available=false")
    assert r.json()["bundles"][0]["id"] == bid
    assert (await c.get("products/" + bid)).status_code == 404
    login("ADMIN")
    rows = (await c.get("admin/audit")).json()
    assert rows[0]["change"]["available"] == [True, False]


@pytest.mark.asyncio
async def test_media_replacement_timeout_keeps_last_key(
    shop, photo_server, monkeypatch
):
    from vse_po_99.infrastructure.storage.s3 import S3Storage

    c, login = shop
    login("ADMIN")
    pid = await publish(c, photo_server, "Унаги", 500)
    before = (await c.get("products/" + pid)).json()["photo"]

    async def unavailable(*args):
        raise TimeoutError

    monkeypatch.setattr(S3Storage, "put", unavailable)
    r = await c.put(
        f"admin/products/{pid}/photo",
        files={"file": ("a.png", photo_server.data, "image/png")},
    )
    assert r.status_code == 202
    assert await photo_server.run(r.json()["key"]) == "media_unavailable"
    assert (await c.get("products/" + pid)).json()["photo"] == before


@pytest.mark.asyncio
async def test_weak_password_is_a_client_error(shop):
    c, _login = shop
    r = await c.post(
        "auth/register",
        json={
            "email": uuid4().hex + "@example.org",
            "password": "short",
            "first_name": "Demo",
            "last_name": "Test",
        },
    )
    assert r.status_code == 422
    assert "short" not in r.text


@pytest.mark.asyncio
async def test_last_admin_is_preserved_in_empty_install(app, shop):
    c, login = shop
    uid = login("ADMIN")
    if os.getenv("VSE_PO_99_TEMPORARY_DATABASE") != "yes":
        pytest.skip("isolated compose only")
    async with app.state.dishka_container() as scope:
        db = await scope.get(AsyncSession)
        await db.execute(
            text("""update users set blocked=true
          where id<>:uid and role='ADMIN' and email like '%@example.org'"""),
            {"uid": uid},
        )
        await db.commit()
    assert (
        await c.put(
            "admin/users/" + uid,
            json={"role": "CHEF", "blocked": False, "reason": "test"},
        )
    ).status_code == 409
    assert (await c.get("admin/users")).status_code == 200


@pytest.mark.asyncio
async def test_parallel_address_preferences_leave_one_primary(shop):
    import asyncio

    c, login = shop
    login("CUSTOMER")
    first = await c.post("addresses", json={"street": "Первая", "house": "1"})
    second = await c.post("addresses", json={"street": "Вторая", "house": "2"})
    assert first.status_code == second.status_code == 200
    addresses = second.json()
    responses = await asyncio.gather(
        *(
            c.put(
                f"addresses/{address['id']}",
                json={**address["data"], "preferred": True},
            )
            for address in addresses
        )
    )
    assert [r.status_code for r in responses] == [200, 200]
    assert sum(a["preferred"] for a in (await c.get("addresses")).json()) == 1
