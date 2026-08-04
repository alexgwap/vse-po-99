import hashlib
import secrets

from pydantic import BaseModel
from redis.asyncio import Redis

from fastapi_email_password.config.auth import AuthConfig
from fastapi_email_password.infrastructure.auth.twofa import scripts


class TFAData(BaseModel):
    user_id: str
    code_hash: str
    attempts_left: int


class RedisTwoFactorCodes:
    def __init__(
        self,
        redis: Redis,
        config: AuthConfig,
    ) -> None:
        self._redis = redis
        self._config = config
        self._verify_script = redis.register_script(scripts.VERIFY_2FA_CODE)

    async def create_code(self, user_id: str) -> str:
        raw_code = f"{secrets.randbelow(1_000_000):06d}"
        data = TFAData(
            user_id=user_id,
            code_hash=_hash(raw_code),
            attempts_left=self._config.twofa_code_max_attempts,
        )
        key = _build_code_key(user_id)
        await self._redis.setex(
            key, self._config.twofa_code_ttl_seconds, data.model_dump_json()
        )
        return raw_code

    async def verify_code(self, raw_code: str, user_id: str) -> bool:
        status, _attempts_left = await self._verify_script(
            keys=[_build_code_key(user_id)],
            args=[_hash(raw_code)],
        )
        return status == 1


def _build_code_key(user_id: str) -> str:
    return f"2fa:{user_id}"


def _hash(raw_code: str) -> str:
    return hashlib.sha256(raw_code.encode()).hexdigest()
