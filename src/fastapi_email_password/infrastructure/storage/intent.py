from pydantic import BaseModel
from redis.asyncio import Redis

from fastapi_email_password.application.dto.photo import (
    PhotoOwnerType,
    UploadIntent,
)
from fastapi_email_password.config.s3 import S3Config


class _IntentData(BaseModel):
    """Redis storage model for a pending upload intent."""

    key: str
    owner_type: str
    owner_id: str
    content_type: str
    created_by: str


class RedisUploadIntentStore:
    def __init__(self, redis: Redis, config: S3Config) -> None:
        self._redis = redis
        self._ttl = config.intent_ttl_seconds

    async def create(self, intent: UploadIntent) -> None:
        data = _IntentData(
            key=intent.key,
            owner_type=intent.owner_type.value,
            owner_id=intent.owner_id,
            content_type=intent.content_type,
            created_by=intent.created_by,
        )
        await self._redis.setex(
            _build_key(intent.key), self._ttl, data.model_dump_json()
        )

    async def consume(self, key: str) -> UploadIntent | None:
        raw = await self._redis.getdel(_build_key(key))
        if raw is None:
            return None
        data = _IntentData.model_validate_json(raw)
        return UploadIntent(
            key=data.key,
            owner_type=PhotoOwnerType(data.owner_type),
            owner_id=data.owner_id,
            content_type=data.content_type,
            created_by=data.created_by,
        )


def _build_key(key: str) -> str:
    return f"upload_intent:{key}"
