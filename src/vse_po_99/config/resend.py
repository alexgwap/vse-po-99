from pydantic import BaseModel, PositiveFloat, SecretStr


class ResendConfig(BaseModel):
    local_mailbox: bool = False
    api_key: SecretStr = SecretStr("resend")
    webhook_signing_secret: SecretStr = SecretStr("resend")
    base_url: str = "https://api.resend.com"
    timeout_seconds: PositiveFloat = 10.0
    user_agent: str = "FastAPI-EmailPassword/0.1"
    sender: str = "Acme <onboarding@resend.dev>"
