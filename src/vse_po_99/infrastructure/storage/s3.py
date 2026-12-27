from __future__ import annotations

import logging
from typing import TYPE_CHECKING, cast

from botocore.exceptions import BotoCoreError

from vse_po_99.application.interfaces.storage import (
    StorageUnavailableError,
)

if TYPE_CHECKING:
    from aiobotocore.client import AioBaseClient
    from types_aiobotocore_s3.client import S3Client

    from vse_po_99.config.s3 import S3Config

from botocore.exceptions import ClientError

from vse_po_99.application.dto.photo import ObjectMeta, PresignedUpload
from vse_po_99.application.interfaces import (
    ObjectReader,
    ObjectRemover,
    ObjectWriter,
    PublicUrlBuilder,
    UploadUrlIssuer,
)

logger = logging.getLogger(__name__)

# botocore surfaces "missing object" under a few codes depending on the call.
_NOT_FOUND_CODES = {"404", "NoSuchKey", "NotFound"}


class S3Storage(
    UploadUrlIssuer,
    PublicUrlBuilder,
    ObjectReader,
    ObjectWriter,
    ObjectRemover,
):
    def __init__(self, client: AioBaseClient, config: S3Config) -> None:
        self._client = cast("S3Client", client)
        self._config = config

    async def issue(self, key: str, content_type: str, size: int) -> PresignedUpload:
        if (self._config.endpoint_url.host or "").endswith(".r2.cloudflarestorage.com"):
            url = await self._client.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": self._config.bucket,
                    "Key": key,
                    "ContentType": content_type,
                    "ContentLength": size,
                },
                ExpiresIn=self._config.presign_expiry_seconds,
            )
            return PresignedUpload(
                key=key,
                url=url,
                method="PUT",
                expires_in=self._config.presign_expiry_seconds,
            )
        post = await self._client.generate_presigned_post(
            Bucket=self._config.bucket,
            Key=key,
            Fields={"Content-Type": content_type},
            Conditions=[
                {"Content-Type": content_type},
                ["content-length-range", 1, self._config.max_upload_bytes],
            ],
            ExpiresIn=self._config.presign_expiry_seconds,
        )
        # Log the key only -- the presigned URL/fields are secret capabilities.
        logger.debug("Issued presigned upload for key %s", key)
        return PresignedUpload(
            key=key,
            url=post["url"],
            fields=post["fields"],
            expires_in=self._config.presign_expiry_seconds,
        )

    async def get(self, key: str) -> bytes | None:
        try:
            resp = await self._client.get_object(Bucket=self._config.bucket, Key=key)
        except ClientError as exc:
            if _is_not_found(exc):
                return None
            raise
        async with resp["Body"] as stream:
            return await stream.read()

    async def head(self, key: str) -> ObjectMeta | None:
        try:
            resp = await self._client.head_object(Bucket=self._config.bucket, Key=key)
        except ClientError as exc:
            if _is_not_found(exc):
                return None
            raise
        return ObjectMeta(
            content_type=resp.get("ContentType", ""),
            size=resp["ContentLength"],
        )

    def public_url(self, key: str) -> str:
        return f"{self._config.public_base_url.rstrip('/')}/{key}"

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        try:
            await self._client.put_object(
                Bucket=self._config.bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
        except (BotoCoreError, ClientError) as exc:
            raise StorageUnavailableError from exc
        logger.info("Stored object %s (%s, %d bytes)", key, content_type, len(data))

    async def delete(self, key: str) -> None:
        await self._client.delete_object(Bucket=self._config.bucket, Key=key)
        logger.info("Deleted object %s", key)


def _is_not_found(exc: ClientError) -> bool:
    return exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES
