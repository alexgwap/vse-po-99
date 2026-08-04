from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.photo import ObjectMeta, PresignedUpload


class UploadUrlIssuer(Protocol):
    """Mints a presigned, size/content-constrained direct-to-S3 upload."""

    async def issue(self, key: str, content_type: str) -> PresignedUpload: ...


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
