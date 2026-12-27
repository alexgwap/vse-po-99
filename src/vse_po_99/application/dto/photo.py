from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True, kw_only=True)
class PresignedUpload:
    """Everything the frontend needs to send a file straight to S3."""

    key: str
    url: str
    fields: dict[str, str] = field(default_factory=dict)
    expires_in: int
    method: str = "POST"


@dataclass(frozen=True, slots=True, kw_only=True)
class ObjectMeta:
    content_type: str
    size: int
