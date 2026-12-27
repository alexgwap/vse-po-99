from uuid import uuid4

import httpx
import pytest

from tests.support.web import (
    address,
    mailbox,
    redis_client,
    register_verified,
    sign_in,
    wait_ready,
)

pytestmark = [pytest.mark.e2e, pytest.mark.asyncio]
PASSWORD = "Synthetic-N2j3!wolf"  # noqa: S105
NEW_PASSWORD = "Another-N7x9!River"  # noqa: S105


async def test_email_change_and_password_reset_revoke_existing_sessions():
    url = f"http://{address('CADDY')}/api/v1/"
    email = f"customer-{uuid4().hex}@example.org"
    new_email = f"new-{uuid4().hex}@example.org"

    async with (
        redis_client() as redis,
        httpx.AsyncClient(base_url=url, timeout=8, trust_env=False) as customer,
        httpx.AsyncClient(base_url=url, timeout=8, trust_env=False) as peer,
    ):
        await wait_ready(customer)
        await register_verified(customer, redis, email, PASSWORD)
        await sign_in(customer, redis, email, PASSWORD)
        await sign_in(peer, redis, email, PASSWORD)

        response = await customer.post(
            "me/email",
            json={"email": new_email, "password": PASSWORD},
            headers={"Origin": "http://untrusted.example.org"},
        )
        assert response.status_code == 403
        assert await redis.get(f"demo:mail:{new_email}") is None

        response = await customer.post(
            "me/email",
            json={
                "email": new_email,
                "password": PASSWORD,
            },
        )
        assert response.status_code == 202
        code = await mailbox(redis, new_email)
        response = await customer.post("me/email/verify", json={"code": code})
        assert response.status_code == 204
        assert (await customer.get("users/me")).status_code == 401
        assert (await peer.get("users/me")).status_code == 401
        await sign_in(customer, redis, new_email, PASSWORD)
        assert (await customer.get("me/contact")).json()["email"] == new_email

        await redis.delete(f"demo:mail:{new_email}")
        assert (
            await customer.post(
                "auth/password-reset/request", json={"email": new_email}
            )
        ).status_code == 202
        token = (await mailbox(redis, new_email)).rsplit("/", 1)[-1]
        reset = {"token": token, "new_password": NEW_PASSWORD}
        assert (
            await peer.post("auth/password-reset/confirm", json=reset)
        ).status_code == 204
        assert (await customer.get("users/me")).status_code == 401
        assert (
            await peer.post("auth/password-reset/confirm", json=reset)
        ).status_code == 400
        await sign_in(peer, redis, new_email, NEW_PASSWORD)
        assert (await peer.get("users/me")).status_code == 200
