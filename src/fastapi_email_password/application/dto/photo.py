from dataclasses import dataclass, field
from enum import StrEnum


class PhotoOwnerType(StrEnum):
    USER = "user"
    PRODUCT = "product"


@dataclass(frozen=True, slots=True, kw_only=True)
class PhotoUploadPolicy:
    """Upload constraints, projected from ``S3Config`` into the app layer."""

    allowed_content_types: frozenset[str]
    max_bytes: int


@dataclass(frozen=True, slots=True, kw_only=True)
class UploadIntent:
    """One-time record tying a pending upload key to its owner and creator."""

    key: str
    owner_type: PhotoOwnerType
    owner_id: str
    content_type: str
    created_by: str


@dataclass(frozen=True, slots=True, kw_only=True)
class PresignedUpload:
    """Everything the frontend needs to POST a file straight to S3."""

    key: str
    url: str
    fields: dict[str, str] = field(default_factory=dict)
    expires_in: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ObjectMeta:
    content_type: str
    size: int
