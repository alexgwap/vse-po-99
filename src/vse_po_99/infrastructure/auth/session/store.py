from __future__ import annotations

import hashlib
import logging
import secrets
import time
from typing import TYPE_CHECKING

from vse_po_99.application.errors import (
    InvalidTwoFactorCodeError,
    LoginChallengeExpiredError,
)
from vse_po_99.infrastructure.auth.session import scripts
from vse_po_99.infrastructure.auth.session.mapper import SessionMapper
from vse_po_99.infrastructure.auth.session.models import SessionData
from vse_po_99.infrastructure.auth.twofa import (
    scripts as challenge_scripts,
)
from vse_po_99.infrastructure.auth.twofa.code import (
    challenge_key,
    digest,
    failures_key,
    token_key,
)

if TYPE_CHECKING:
    from redis.asyncio import Redis

    from vse_po_99.application.dto.session import SessionDto
    from vse_po_99.config.auth import AuthConfig
    from vse_po_99.config.session import SessionConfig

logger = logging.getLogger(__name__)


class RedisSessionStore:
    _mapper = SessionMapper()

    def __init__(self, redis: Redis, config: SessionConfig, auth: AuthConfig) -> None:
        self._redis = redis
        self._config = config
        self._auth = auth
        self._create_script = redis.register_script(scripts.CREATE_SESSION)
        self._complete_login = redis.register_script(
            challenge_scripts.CLAIM_CHALLENGE + scripts.CREATE_SESSION
        )
        self._touch_script = redis.register_script(scripts.TOUCH_SESSION)
        self._delete_script = redis.register_script(scripts.DELETE_SESSION)
        self._delete_many_script = redis.register_script(scripts.DELETE_SESSIONS)

    async def create(self, user_id: str, email: str, user_agent: str) -> str:
        return await self._create(user_id, email, user_agent)

    async def complete_login(
        self,
        user_id: str,
        email: str,
        user_agent: str,
        token: str,
        code: str,
        password_hash: str,
        access_version: int = 0,
    ) -> str:
        return await self._create(
            user_id,
            email,
            user_agent,
            access_version=access_version,
            login_credentials=(token, code, password_hash),
        )

    async def _create(
        self,
        user_id: str,
        email: str,
        user_agent: str,
        *,
        access_version: int = 0,
        login_credentials: tuple[str, str, str] | None = None,
    ) -> str:
        now = int(time.time())
        raw_session_id = secrets.token_urlsafe(32)
        session_hash = _hash(raw_session_id)
        sid_key = _build_session_key(session_hash)
        uid_key = _build_user_key(user_id)
        data = SessionData(
            session_id=session_hash,
            user_id=user_id,
            email=email,
            user_agent=user_agent,
            access_version=access_version,
        )

        keys = [sid_key, uid_key]
        args: list[str | int] = [
            session_hash,
            self._config.ttl_seconds,
            now,
            self._config.max_per_user,
            data.model_dump_json(),
        ]
        script = self._create_script
        if login_credentials is not None:
            token, code, password_hash = login_credentials
            keys.extend(
                [challenge_key(user_id), token_key(token), failures_key(user_id)]
            )
            args.extend(
                [
                    digest(code),
                    digest(password_hash),
                    self._auth.twofa_code_max_attempts,
                    self._auth.twofa_code_ttl_seconds,
                ]
            )
            script = self._complete_login

        evicted = await script(keys=keys, args=args)
        if evicted == -1:
            raise LoginChallengeExpiredError()
        if evicted == -2:
            raise InvalidTwoFactorCodeError()

        if evicted:
            logger.info(
                "Evicted %d session(s) for user %s: %s",
                len(evicted),
                user_id,
                evicted,
            )

        return raw_session_id

    async def get(self, session_id: str) -> SessionDto | None:
        session_hash = _hash(session_id)
        raw = await self._redis.get(_build_session_key(session_hash))
        if raw is None:
            return None
        return self._mapper.to_dto(SessionData.model_validate_json(raw))

    async def update(self, session_id: str) -> bool:
        session_hash = _hash(session_id)
        session = await self._get_by_hash(session_hash)
        if session is None:
            return False

        refreshed = await self._touch_script(
            keys=[
                _build_session_key(session_hash),
                _build_user_key(session.user_id),
            ],
            args=[session_hash, self._config.ttl_seconds, int(time.time())],
        )
        return bool(refreshed)

    async def delete(self, session_id: str) -> bool:
        session_hash = _hash(session_id)
        return await self._delete_by_hash(session_hash)

    async def delete_by_hash(self, session_hash: str) -> bool:
        return await self._delete_by_hash(session_hash)

    async def delete_all(self, user_id: str) -> list[str]:
        return await self._delete_many(user_id, keep_session_hash="")

    async def delete_all_except(self, user_id: str, keep_session_id: str) -> list[str]:
        return await self._delete_many(
            user_id, keep_session_hash=_hash(keep_session_id)
        )

    async def get_active_sessions(self, user_id: str) -> list[SessionDto]:
        members = await self._redis.zrange(_build_user_key(user_id), 0, -1)
        if not members:
            return []

        raw_sessions = await self._redis.mget(
            [_build_session_key(str(session_hash)) for session_hash in members]
        )
        return [
            self._mapper.to_dto(SessionData.model_validate_json(raw))
            for raw in raw_sessions
            if raw is not None
        ]

    async def _get_by_hash(self, session_hash: str) -> SessionData | None:
        raw = await self._redis.get(_build_session_key(session_hash))
        if raw is None:
            return None
        return SessionData.model_validate_json(raw)

    async def _delete_by_hash(self, session_hash: str) -> bool:
        session = await self._get_by_hash(session_hash)
        if session is None:
            return False

        existed = await self._delete_script(
            keys=[
                _build_session_key(session_hash),
                _build_user_key(session.user_id),
            ],
            args=[session_hash],
        )
        return bool(existed)

    async def _delete_many(self, user_id: str, keep_session_hash: str) -> list[str]:
        deleted = await self._delete_many_script(
            keys=[_build_user_key(user_id)],
            args=[_session_key_prefix(), keep_session_hash],
        )
        if deleted:
            logger.info(
                "Deleted %d session(s) for user %s: %s",
                len(deleted),
                user_id,
                deleted,
            )
        return deleted


def _hash(raw_session_id: str) -> str:
    return hashlib.sha256(raw_session_id.encode()).hexdigest()


def _build_session_key(session_hash: str) -> str:
    return f"session:{session_hash}"


def _session_key_prefix() -> str:
    return _build_session_key("")


def _build_user_key(user_id: str) -> str:
    return f"user_sessions:{user_id}"
