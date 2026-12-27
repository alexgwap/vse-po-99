import pytest

pytestmark = [pytest.mark.service, pytest.mark.asyncio]


async def test_saved_address_is_private_and_primary_can_be_deleted(shop):
    client, login = shop
    login("CUSTOMER")
    saved = await client.post(
        "addresses",
        json={
            "street": "Тестовая",
            "house": "7",
            "apartment": "12",
            "preferred": True,
        },
    )
    assert saved.status_code == 200
    (selected,) = saved.json()
    assert selected["preferred"]
    endpoint = f"addresses/{selected['id']}"

    login("CHEF")
    assert (
        await client.put(endpoint, json={"street": "Чужая", "house": "8"})
    ).status_code == 404
    assert (await client.delete(endpoint)).status_code == 404

    login("CUSTOMER")
    assert (await client.get("addresses")).json() == [selected]
    removed = await client.delete(endpoint)
    assert removed.status_code == 200
    assert removed.json() == []
    assert (await client.delete(endpoint)).status_code == 404
