from pydantic import BaseModel

from fastapi_email_password.application.dto.photo import (
    PhotoOwnerType,
    PresignedUpload,
)


class PhotoUploadRequest(BaseModel):
    content_type: str
    size: int
    owner_type: PhotoOwnerType
    owner_id: str | None = None


class PhotoUploadResponse(BaseModel):
    key: str
    url: str
    fields: dict[str, str]
    expires_in: int

    @classmethod
    def from_dto(cls, dto: PresignedUpload) -> PhotoUploadResponse:
        return cls(
            key=dto.key,
            url=dto.url,
            fields=dto.fields,
            expires_in=dto.expires_in,
        )


class PhotoCompleteRequest(BaseModel):
    key: str


class PhotoUrlResponse(BaseModel):
    url: str
