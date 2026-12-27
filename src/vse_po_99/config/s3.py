from pydantic import BaseModel, HttpUrl, PositiveInt, SecretStr, computed_field


class S3Config(BaseModel):
    public_origin: HttpUrl | None = None
    endpoint_url: HttpUrl = HttpUrl("http://minio:9000")
    region: str = "us-east-1"
    bucket: str = "photos"
    access_key: SecretStr = SecretStr("minioadmin")
    secret_key: SecretStr = SecretStr("minioadmin")
    presign_expiry_seconds: PositiveInt = 600
    max_upload_bytes: PositiveInt = 5 * 1024 * 1024
    allowed_content_types: tuple[str, ...] = (
        "image/jpeg",
        "image/png",
        "image/webp",
    )
    webp_quality: int = 80

    @computed_field
    @property
    def public_base_url(self) -> str:
        if self.public_origin:
            return str(self.public_origin).rstrip("/")
        return f"{self.endpoint_url.unicode_string().rstrip('/')}/{self.bucket}"
