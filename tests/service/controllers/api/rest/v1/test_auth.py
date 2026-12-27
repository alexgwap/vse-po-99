import pytest

from vse_po_99.application.interfaces import SessionSigner, SessionStore
from vse_po_99.config.settings import get_settings


@pytest.mark.service
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("command", "current_survives", "peer_survives"),
    [
        ("logout", False, True),
        ("logout-all", False, False),
        ("logout-others", True, False),
    ],
)
async def test_logout_commands_revoke_only_intended_sessions(
    app, shop, command, current_survives, peer_survives
):
    client, login = shop
    user_id = login("CUSTOMER")
    cookie_name = get_settings().session.cookie_name
    original_cookie = client.cookies.get(cookie_name)
    async with app.state.dishka_container() as scope:
        store = await scope.get(SessionStore)
        signer = await scope.get(SessionSigner)
        peer_session = await store.create(user_id, f"{user_id}@example.org", "peer")
        peer_cookie = signer.sign(peer_session)

    before = await client.get("auth/sessions")
    assert before.status_code == 200
    assert sorted(before.json(), key=lambda entry: entry["user_agent"]) == [
        {"user_id": user_id, "user_agent": "peer"},
        {"user_id": user_id, "user_agent": "test"},
    ]

    response = await client.post(f"auth/{command}")
    assert response.status_code == 204
    assert response.content == b""
    assert ("Max-Age=0" in response.headers.get("set-cookie", "")) is (
        not current_survives
    )

    for token, survives in (
        (original_cookie, current_survives),
        (peer_cookie, peer_survives),
    ):
        client.cookies.clear()
        client.cookies.set(cookie_name, token)
        result = await client.get("auth/sessions")
        assert result.status_code == (200 if survives else 401)
        if survives:
            assert len(result.json()) == 1

    login("ADMIN")
    assert (await client.get("auth/sessions")).status_code == 200
