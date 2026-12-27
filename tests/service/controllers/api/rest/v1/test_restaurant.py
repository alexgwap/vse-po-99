from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

pytestmark = [pytest.mark.service, pytest.mark.asyncio]


async def test_public_slug_targets_vanish_when_expired_or_disabled(shop):
    client, login = shop
    login("ADMIN")
    slug = uuid4().hex
    page = {"kind": "page", "slug": slug, "title": "Напитки"}
    saved = await client.post("admin/content", json=page)
    assert saved.status_code == 200
    page_id = saved.json()["id"]
    link = "/pages/" + slug
    banner = await client.post(
        "admin/content",
        json={
            "kind": "banner",
            "slug": uuid4().hex,
            "title": "Баннер",
            "target": link,
        },
    )
    assert banner.status_code == 200
    banner_id = banner.json()["id"]
    expired = await client.post(
        "admin/content",
        json={
            "kind": "collection",
            "slug": uuid4().hex,
            "title": "Старая подборка",
            "ends": (datetime.now(UTC) - timedelta(days=1)).isoformat(),
        },
    )
    assert expired.status_code == 200
    expired_slug = expired.json()["slug"]

    async def banner_target():
        home = await client.get("home")
        assert home.status_code == 200
        return next(
            card["target"] for card in home.json()["content"] if card["id"] == banner_id
        )

    login(None)
    assert (await client.get("pages/" + slug)).json()["id"] == page_id
    assert (await client.get("sections/" + expired_slug)).status_code == 404
    assert await banner_target() == link

    login("ADMIN")
    disabled = await client.put(
        f"admin/content/{page_id}", json=page | {"enabled": False}
    )
    assert disabled.status_code == 200
    internal = (await client.get("admin/content")).json()["content"]
    assert next(card["target"] for card in internal if card["id"] == banner_id) == link
    login(None)
    assert (await client.get("pages/" + slug)).status_code == 404
    assert await banner_target() is None
