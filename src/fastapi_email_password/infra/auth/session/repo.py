import hashlib
import logging
import secrets
import time

from pydantic import BaseModel, EmailStr
from redis.asyncio import Redis

from fastapi_email_password.config.auth import AuthConfig
from fastapi_email_password.infra.auth.session import scripts

logger = logging.getLogger(__name__)


class SessionData(BaseModel):
    session_id: str
    user_id: str
    email: EmailStr


class SessionRepo:
    def __init__(self, redis: Redis, config: AuthConfig) -> None:
        self._redis = redis
        self._config = config
        self._create_script = redis.register_script(scripts.CREATE_SESSION)
        self._touch_script = redis.register_script(scripts.TOUCH_SESSION)
        self._delete_script = redis.register_script(scripts.DELETE_SESSION)
        self._delete_many_script = redis.register_script(scripts.DELETE_SESSIONS)

    async def create(self, user_id: str, email: str) -> str:
        now = int(time.time())
        raw_session_id = secrets.token_urlsafe(32)
        session_hash = _hash(raw_session_id)
        sid_key = _build_session_key(session_hash)
        uid_key = _build_user_key(user_id)
        data = SessionData(session_id=session_hash, user_id=user_id, email=email)

        evicted = await self._create_script(
            keys=[sid_key, uid_key],
            args=[
                session_hash,
                self._config.session_ttl_seconds,
                now,
                self._config.max_sessions_per_user,
                data.model_dump_json(),
            ],
        )

        if evicted:
            logger.info(
                "Evicted %d session(s) for user %s: %s",
                len(evicted),
                user_id,
                evicted,
            )

        return raw_session_id

    async def get(self, session_id: str) -> SessionData | None:
        session_hash = _hash(session_id)
        raw = await self._redis.get(_build_session_key(session_hash))
        if raw is None:
            return None
        return SessionData.model_validate_json(raw)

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
            args=[session_hash, self._config.session_ttl_seconds, int(time.time())],
        )
        return bool(refreshed)

    async def delete(self, session_id: str) -> bool:
        session_hash = _hash(session_id)
        return await self._delete_by_hash(session_hash)

    async def delete_by_hash(self, session_hash: str) -> bool:
        """Отзыв сессии по её публичному хешу — для 'разлогинить это устройство'
        из списка активных сессий (когда raw session_id недоступен)."""
        return await self._delete_by_hash(session_hash)

    async def delete_all(self, user_id: str) -> list[str]:
        return await self._delete_many(user_id, keep_session_hash="")

    async def delete_all_except(self, user_id: str, keep_session_id: str) -> list[str]:
        return await self._delete_many(
            user_id, keep_session_hash=_hash(keep_session_id)
        )

    async def get_active_sessions(self, user_id: str) -> list[SessionData]:
        members = await self._redis.zrange(_build_user_key(user_id), 0, -1)
        if not members:
            return []

        raw_sessions = await self._redis.mget(
            [_build_session_key(str(session_hash)) for session_hash in members]
        )
        return [
            SessionData.model_validate_json(raw)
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
