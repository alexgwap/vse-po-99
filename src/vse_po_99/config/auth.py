from typing import Literal, final

from pydantic import BaseModel, PositiveInt


@final
class AuthConfig(BaseModel):
    session_cookie_name: str = "session"
    cookie_secure: bool = False
    cookie_domain: str = "localhost"
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    login_token_ttl_seconds: PositiveInt = 300
    password_reset_ttl_seconds: PositiveInt = 900
    password_reset_resend_cooldown_seconds: PositiveInt = 60
    verification_url_ttl_seconds: PositiveInt = 900
    twofa_code_ttl_seconds: PositiveInt = 900
    twofa_code_max_attempts: PositiveInt = 5
