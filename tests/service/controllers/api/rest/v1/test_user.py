import httpx
import pytest
from dishka import Provider, Scope, make_async_container, provide
from dishka.integrations.fastapi import FastapiProvider
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from vse_po_99.application.interfaces import (
    EmailChangeStore,
    EmailVerificationTokenStore,
    LoginChallengeStore,
    PasswordResetTokenStore,
    SessionSigner,
    SessionStore,
)
from vse_po_99.config.settings import Settings
from vse_po_99.ioc.di import get_providers

pytestmark = [
    pytest.mark.service,
    pytest.mark.postgres,
    pytest.mark.redis,
    pytest.mark.asyncio,
]


async def test_delete_own_account_over_http(app, pg_shop, redis_client, monkeypatch):
    class TestInfrastructure(Provider):
        @provide(scope=Scope.APP, override=True)
        def db_factory(self) -> async_sessionmaker[AsyncSession]:
            return pg_shop.sessions

        @provide(scope=Scope.APP, override=True)
        def redis(self) -> Redis:
            return redis_client

    container = make_async_container(
        *get_providers(), TestInfrastructure(), FastapiProvider()
    )
    monkeypatch.setattr(app.state, "dishka_container", container)
    user = pg_shop.customer
    try:
        settings = await container.get(Settings)
        signer = await container.get(SessionSigner)
        sessions = await container.get(SessionStore)
        challenges = await container.get(LoginChallengeStore)
        verification = await container.get(EmailVerificationTokenStore)
        reset = await container.get(PasswordResetTokenStore)
        active = await sessions.create(user.id, user.email, "test")
        other = await sessions.create(user.id, user.email, "test other session")
        challenge, _ = await challenges.create(
            user.id, user.email, user.login_credential
        )
        verification_token = await verification.create(user.id)
        reset_token = await reset.create_if_allowed(user.id)
        assert reset_token is not None
        async with container() as scope:
            email_changes = await scope.get(EmailChangeStore)
            new_email_code = await email_changes.create(
                user.id, "pending@example.org", user.password_hash
            )

        cookie = settings.session.cookie_name
        active_cookie = {"cookie": f"{cookie}={signer.sign(active)}"}
        other_cookie = {"cookie": f"{cookie}={signer.sign(other)}"}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://test/api/v1/"
        ) as client:
            assert (await client.delete("users/me")).status_code == 401
            assert (
                await client.get("users/me", headers=active_cookie)
            ).status_code == 200
            assert (
                await client.get("users/me", headers=other_cookie)
            ).status_code == 200
            response = await client.delete("users/me", headers=active_cookie)
            assert response.status_code == 204
            assert response.content == b""
            assert f"{cookie}=" in response.headers["set-cookie"]
            assert "Max-Age=0" in response.headers["set-cookie"]
            assert (
                await client.get("users/me", headers=active_cookie)
            ).status_code == 401
            assert (
                await client.get("users/me", headers=other_cookie)
            ).status_code == 401

        assert await sessions.get(active) is None
        assert await sessions.get(other) is None
        assert await challenges.get_email(challenge) is None
        assert await verification.peek(verification_token) is None
        assert await reset.peek(reset_token) is None
        async with container() as scope:
            email_changes = await scope.get(EmailChangeStore)
            assert (
                await email_changes.claim(user.id, new_email_code, user.password_hash)
                is None
            )
    finally:
        await container.close()
