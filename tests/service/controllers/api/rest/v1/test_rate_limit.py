from collections import Counter

import httpx
import pytest
from dishka import Provider, Scope, make_async_container
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI, Response

from vse_po_99.application.dto.session import SessionDto
from vse_po_99.application.interactors.auth import (
    AuthenticateInteractor,
    ChangePasswordInteractor,
)
from vse_po_99.application.interfaces.rate_limiter import (
    RateLimiter,
    RateLimiterUnavailableError,
)
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.router import build_v1_router
from vse_po_99.domain.user import User

pytestmark = [pytest.mark.service, pytest.mark.asyncio]


async def test_register_route_rejects_burst_with_retry_after(shop):
    client, login = shop
    login(None)
    for _ in range(5):
        response = await client.post("auth/register", json={"email": "invalid"})
        assert response.status_code == 422
        assert '"invalid"' not in response.text

    limited = await client.post("auth/register", json={"email": "invalid"})
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "600"
    assert (await client.get("home")).status_code == 200


async def test_rate_limit_identity_and_sensitive_budgets():
    settings = Settings(_env_file=None)
    calls = []
    checked_tokens = []
    changes = []

    class Auth:
        async def identify(self, token):
            checked_tokens.append(token)
            user_id, separator, _ = token.partition("-")
            if not separator:
                return None
            email = f"{user_id}@example.org"
            return (
                SessionDto(
                    session_id=token, user_id=user_id, email=email, user_agent=""
                ),
                User(
                    id=user_id,
                    email=email,
                    first_name="Test",
                    last_name="User",
                    is_verified=True,
                    password_hash="unused",  # noqa: S106 - Synthetic user.
                ),
            )

    class RecordingLimiter:
        def __init__(self):
            self.counts = Counter()
            self.unavailable = False

        async def is_limited(self, maximum, window, endpoint, identity):
            calls.append((maximum, window, endpoint, identity))
            if self.unavailable:
                raise RateLimiterUnavailableError
            key = endpoint, identity
            self.counts[key] += 1
            return self.counts[key] > maximum

    class ChangePassword:
        async def __call__(self, session, current_password, new_password):
            changes.append(session.user_id)

    limiter = RecordingLimiter()
    providers = Provider(scope=Scope.APP)
    providers.provide(lambda: settings, provides=Settings)
    providers.provide(Auth, provides=AuthenticateInteractor)
    providers.provide(ChangePassword, provides=ChangePasswordInteractor)
    providers.provide(lambda: limiter, provides=RateLimiter)
    configured_app = FastAPI()
    router = build_v1_router(settings.app)

    @router.get("/rate-limit-probe", status_code=204)
    async def probe():
        return Response(status_code=204)

    configured_app.include_router(router)
    setup_dishka(
        container := make_async_container(providers, FastapiProvider()), configured_app
    )
    transport = httpx.ASGITransport(app=configured_app, client=("192.0.2.1", 1234))

    try:
        async with httpx.AsyncClient(
            transport=transport, base_url="https://test/api/v1/"
        ) as client:
            for token in (None, "invalid", "alice-first", "alice-second", "bob-first"):
                client.cookies.clear()
                if token:
                    client.cookies.set(settings.session.cookie_name, token)
                assert (await client.get("rate-limit-probe")).status_code == 204
            assert [(maximum, identity) for maximum, _, _, identity in calls] == [
                (90, "ip:192.0.2.1"),
                (90, "ip:192.0.2.1"),
                (120, "user:alice"),
                (120, "user:alice"),
                (120, "user:bob"),
            ]

            for path, maximum, window in (
                ("auth/register", 5, 600),
                ("auth/login", 6, 300),
                ("auth/2fa/verify", 10, 300),
                ("auth/password-reset/request", 3, 900),
                ("auth/password-reset/confirm", 6, 300),
                ("me/email", 3, 900),
                ("me/email/verify", 5, 900),
            ):
                key = "user:bob" if path.startswith("me/") else "ip:192.0.2.1"
                endpoint = f"POST:/api/v1/{path}"
                limiter.counts[endpoint, key] = maximum
                assert (await client.post(path, json={})).status_code == 429
                assert calls[-1] == (maximum, window, endpoint, key)
            assert checked_tokens == [
                "invalid",
                "alice-first",
                "alice-second",
                "bob-first",
                "bob-first",
                "bob-first",
            ]

            body = {
                "current_password": "current-password",
                "new_password": "new-password",
            }
            for token in ("alice-first", "alice-second"):
                client.cookies.set(settings.session.cookie_name, token)
                assert (
                    await client.post("auth/password/change", json=body)
                ).status_code == 204
            assert changes == ["alice", "alice"]
            assert checked_tokens[-2:] == ["alice-first", "alice-second"]
            endpoint = "POST:/api/v1/auth/password/change"
            assert calls[-1] == (5, 900, endpoint, "user:alice")
            limiter.counts[endpoint, "user:alice"] = 5
            limited = await client.post("auth/password/change", json=body)
            assert limited.status_code == 429
            assert limited.headers["retry-after"] == "900"

            limiter.unavailable = True
            assert (await client.post("auth/login", json={})).status_code == 503
            assert (
                await client.post("auth/password/change", json=body)
            ).status_code == 503
            assert (await client.get("rate-limit-probe")).status_code == 204
    finally:
        await container.close()
