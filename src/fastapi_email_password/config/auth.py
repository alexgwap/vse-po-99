from typing import Literal, final

from pydantic import BaseModel, PositiveInt, SecretStr


@final
class AuthConfig(BaseModel):
    session_cookie_name: str = "session"
    session_ttl_seconds: PositiveInt = 86400
    max_sessions_per_user: PositiveInt = 5
    cookie_secure: bool = False
    cookie_domain: str = "localhost"
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    login_token_ttl_seconds: PositiveInt = 900
    secret_key: SecretStr = SecretStr("dev-insecure-session-secret-change-me")
    signer_salt: str = "session:v1"
    password_pepper: SecretStr = SecretStr("dev-insecure-password-pepper-change-me")
    argon2_time_cost: PositiveInt = 2
    argon2_memory_cost: PositiveInt = 65536

    password_min_length: PositiveInt = 8
    password_max_length: PositiveInt = 128
    password_require_letter: bool = True
    password_require_digit: bool = True
    password_require_upper: bool = False
    password_require_lower: bool = False
    password_require_special: bool = False


@final
class EmailVerificationConfig(BaseModel):
    verification_url_ttl_seconds: PositiveInt = 900
    signer_salt: str = "session:v1"
