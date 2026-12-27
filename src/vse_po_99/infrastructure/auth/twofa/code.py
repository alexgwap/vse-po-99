from __future__ import annotations

import hashlib
import secrets
from typing import TYPE_CHECKING, cast

from redis.asyncio import Redis  # noqa: TC002 - Dishka reads this annotation

from vse_po_99.infrastructure.auth.twofa import scripts

if TYPE_CHECKING:
    from vse_po_99.config.auth import AuthConfig


class RedisLoginChallengeStore:
    def __init__(self, redis: Redis, config: AuthConfig) -> None:
        self._redis = redis
        self._ttl = min(config.login_token_ttl_seconds, config.twofa_code_ttl_seconds)
        self._issue = redis.register_script(scripts.ISSUE_CHALLENGE)
        self._invalidate = redis.register_script(scripts.INVALIDATE_CHALLENGE)

    async def create(
        self, user_id: str, email: str, password_hash: str
    ) -> tuple[str, str]:
        token = secrets.token_urlsafe(32)
        code = f"{secrets.randbelow(1_000_000):06d}"
        await self._issue(
            keys=[challenge_key(user_id), token_key(token)],
            args=[email, digest(code), digest(password_hash), self._ttl],
        )
        return token, code

    async def get_email(self, token: str) -> str | None:
        return cast("str | None", await self._redis.get(token_key(token)))

    async def invalidate(self, user_id: str) -> None:
        await self._invalidate(keys=[challenge_key(user_id)])


def challenge_key(user_id: str) -> str:
    return f"login_challenge:{user_id}"


def token_key(token: str) -> str:
    return f"login_challenge:token:{digest(token)}"


def failures_key(user_id: str) -> str:
    return f"login_challenge:failures:{user_id}"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class EmailCodes:
    def __init__(self, redis: Redis):
        self.redis = redis

    async def invalidate(self, uid: str) -> None:
        await self.redis.delete("email_change:" + uid, "email_attempts:" + uid)

    async def create(self, uid, email, credential):
        while True:
            code = f"{secrets.randbelow(1_000_000):06d}"
            issued = await self.redis.eval(
                scripts.ISSUE_EMAIL_CHANGE_CODE,
                1,
                "email_change:" + uid,
                digest(code + credential),
                email,
            )
            if issued:
                return code

    async def claim(self, uid, code, credential):
        return await self.redis.eval(
            """
        local data=redis.call('GET',KEYS[1])
        if not data then return nil end
        local attempts=redis.call('INCR',KEYS[2])
        if attempts==1 then redis.call('EXPIRE',KEYS[2],300) end
        if attempts>5 or string.sub(data,1,64)~=ARGV[1] then return nil end
        redis.call('DEL',KEYS[1],KEYS[2])
        return string.sub(data,65)
        """,
            2,
            "email_change:" + uid,
            "email_attempts:" + uid,
            digest(code + credential),
        )
