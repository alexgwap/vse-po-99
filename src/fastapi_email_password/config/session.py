from pydantic import BaseModel, PositiveInt, SecretStr


class SessionConfig(BaseModel):
    cookie_name: str = "session"
    cookie_secure: bool = True
    ttl_seconds: PositiveInt = 86400
    max_per_user: PositiveInt = 5
    secret_key: SecretStr = SecretStr("dev-insecure-session-secret-change-me")
    signer_salt: str = "session:v1"
