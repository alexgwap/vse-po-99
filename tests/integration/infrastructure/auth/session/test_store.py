import asyncio
from uuid import uuid4

import pytest

from vse_po_99.config.auth import AuthConfig
from vse_po_99.config.session import SessionConfig
from vse_po_99.infrastructure.auth.session.store import RedisSessionStore
from vse_po_99.infrastructure.auth.twofa.code import RedisLoginChallengeStore

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


async def test_one_challenge_creates_one_session_under_concurrent_redemption(
    redis_client,
):
    from vse_po_99.application.errors import LoginChallengeExpiredError

    user = str(uuid4())
    email = "test@example.org"
    credential = uuid4().hex
    config = AuthConfig()
    challenge = RedisLoginChallengeStore(redis_client, config)
    sessions = RedisSessionStore(redis_client, SessionConfig(), config)
    token, code = await challenge.create(user, email, credential)

    async def verify():
        try:
            return await sessions.complete_login(
                user, email, "integration", token, code, credential, access_version=4
            )
        except LoginChallengeExpiredError:
            return None

    async with asyncio.timeout(5):
        async with asyncio.TaskGroup() as group:
            requests = [group.create_task(verify()) for _ in range(2)]

    winners = [request.result() for request in requests if request.result()]
    assert len(winners) == 1
    assert await challenge.get_email(token) is None
    active = await sessions.get_active_sessions(user)
    assert len(active) == 1
    assert active[0].access_version == 4
    assert await sessions.delete(winners[0])
    assert not await sessions.update(winners[0])
    assert await sessions.get_active_sessions(user) == []
