from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.photo import ObjectMeta, PresignedUpload


class UploadUrlIssuer(Protocol):
    """Mints a presigned, size/content-constrained direct-to-S3 upload."""

    async def issue(
        self, key: str, content_type: str, size: int
    ) -> PresignedUpload: ...


class PublicUrlBuilder(Protocol):
    """Builds the public, permanent view URL for a stored object."""

    def public_url(self, key: str) -> str: ...


class ObjectReader(Protocol):
    async def get(self, key: str) -> bytes | None: ...

    async def head(self, key: str) -> ObjectMeta | None: ...


class ObjectWriter(Protocol):
    async def put(self, key: str, data: bytes, content_type: str) -> None: ...


class ObjectRemover(Protocol):
    async def delete(self, key: str) -> None: ...


class StorageUnavailableError(Exception):
    """Object storage did not acknowledge a write."""
