import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.http import publish
from vse_po_99.application.interfaces.photo_upload_store import PhotoUploadStore
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.product import Product

pytestmark = [pytest.mark.service, pytest.mark.asyncio]


async def test_storage_rejection_preserves_photo_and_allows_same_upload_retry(
    app, shop, photo_server
):
    client, login = shop
    login("ADMIN")
    pid = await publish(client, photo_server, "Ролл", "99.50")
    url = f"products/{pid}"
    old_url = (await client.get(url)).json()["photo"]

    async def photo_state():
        async with app.state.dishka_container() as scope:
            db = await scope.get(AsyncSession)
            key = await db.scalar(select(Product.photo_key).where(Product.id == pid))
            changes = await db.scalars(
                select(AuditEntry.change)
                .where(
                    AuditEntry.target == f"product/{pid}",
                    AuditEntry.change.has_key("photo"),
                )
                .order_by(AuditEntry.id)
            )
            return key, changes.all()

    async def queued_data(key):
        async with app.state.dishka_container() as scope:
            return await (await scope.get(PhotoUploadStore)).get(key)

    old_key, old_changes = await photo_state()
    accepted = await client.put(
        f"admin/products/{pid}/photo",
        files={"file": ("sample.png", photo_server.data, "image/png")},
    )
    assert accepted.status_code == 202
    key = accepted.json()["key"]
    photo_server.denied_keys.add(key)

    assert await photo_server.run(key) == "media_unavailable"
    assert photo_server.received_keys.count(key) == 1
    assert await photo_state() == (old_key, old_changes)
    assert (await client.get(url)).json()["photo"] == old_url
    assert await queued_data(key) == photo_server.data

    photo_server.denied_keys.remove(key)
    assert await photo_server.run(key) is None
    assert photo_server.received_keys.count(key) == 2
    assert await photo_state() == (key, [*old_changes, {"photo": [old_key, key]}])
    assert (await client.get(url)).json()["photo"].endswith("/" + key)
    assert await queued_data(key) is None


@pytest.mark.parametrize("reason", ["invalid_image", "revoked_admin"])
async def test_ineligible_upload_is_discarded_before_storage(
    app, shop, photo_server, reason
):
    client, login = shop
    uploader = login("ADMIN")
    pid = await publish(client, photo_server, "Приёмка", "99.50")
    old_url = (await client.get(f"products/{pid}")).json()["photo"]
    data = b"bad" if reason == "invalid_image" else photo_server.data
    accepted = await client.put(
        f"admin/products/{pid}/photo",
        files={"file": ("sample.png", data, "image/png")},
    )
    assert accepted.status_code == 202
    key = accepted.json()["key"]

    if reason == "revoked_admin":
        from sqlalchemy import update

        from vse_po_99.infrastructure.db.models.user import User

        async with app.state.dishka_container() as scope:
            db = await scope.get(AsyncSession)
            await db.execute(
                update(User).where(User.id == uploader).values(blocked=True)
            )
            await db.commit()

    assert await photo_server.run(key) is None
    assert key not in photo_server.received_keys
    assert (await client.get(f"products/{pid}")).json()["photo"] == old_url
    async with app.state.dishka_container() as scope:
        assert await (await scope.get(PhotoUploadStore)).get(key) is None


async def test_delayed_photo_job_keeps_newer_published_photo(shop, photo_server):
    client, login = shop
    login("ADMIN")
    pid = await publish(client, photo_server, "Очередь фото", "99.50")

    async def upload():
        response = await client.put(
            f"admin/products/{pid}/photo",
            files={"file": ("sample.png", photo_server.data, "image/png")},
        )
        assert response.status_code == 202
        return response.json()["key"]

    first, second = await upload(), await upload()
    assert first < second
    assert await photo_server.run(second) is None
    assert await photo_server.run(first) is None

    details = await client.get(f"products/{pid}")
    assert details.status_code == 200
    assert details.json()["photo"].endswith("/" + second)
    response = await client.get("admin/audit")
    assert response.status_code == 200
    changes = [
        row["change"]["photo"][1]
        for row in response.json()
        if row["target"] == f"product/{pid}" and "photo" in row["change"]
    ]
    assert len(changes) == 2
    assert second in changes
    assert first not in changes
