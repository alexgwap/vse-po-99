from __future__ import annotations

import asyncio
import os
import re
from typing import cast

import httpx
import pytest
from redis.asyncio import Redis


def address(name: str) -> str:
    value = os.getenv(f"VSE99_E2E_{name}", "")
    if not value.startswith("127.0.0.1:"):
        pytest.fail(f"{name} must be provided by scripts/e2e.sh on loopback")
    return value


def redis_client() -> Redis:
    return Redis.from_url(
        f"redis://{address('REDIS')}",
        password=os.environ["TEST_REDIS_PASSWORD"],
        decode_responses=True,
    )


async def wait_ready(client: httpx.AsyncClient):
    async with asyncio.timeout(30):
        while True:
            try:
                response = await client.get("home")
                if response.status_code == 200:
                    return
            except httpx.TransportError:
                pass
            await asyncio.sleep(0.25)


async def mailbox(redis: Redis, email: str) -> str:
    async with asyncio.timeout(20):
        while True:
            if value := await redis.get(f"demo:mail:{email}"):
                for line in cast("str", value).splitlines():
                    if line.startswith(("http://", "https://")) or re.fullmatch(
                        r"[0-9]{6}", line
                    ):
                        return line
                pytest.fail("The email has no standalone confirmation link or code")
            await asyncio.sleep(0.1)


async def register_verified(
    client: httpx.AsyncClient, redis: Redis, email: str, password: str
):
    response = await client.post(
        "auth/register",
        json={
            "email": email,
            "password": password,
            "first_name": "Test",
            "last_name": "User",
        },
    )
    assert response.status_code == 202
    link = await mailbox(redis, email)
    assert link.startswith("http://shop.example.org/")
    token = link.rsplit("/", 1)[-1]
    response = await client.post("auth/verify-email", json={"token": token})
    assert response.status_code == 204


async def sign_in(client: httpx.AsyncClient, redis: Redis, email: str, password: str):
    await redis.delete(f"demo:mail:{email}")
    response = await client.post(
        "auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200
    challenge = response.json()["login_token"]
    code = await mailbox(redis, email)
    response = await client.post(
        "auth/2fa/verify", json={"login_token": challenge, "code": code}
    )
    assert response.status_code == 204
    assert "httponly" in response.headers["set-cookie"].lower()
