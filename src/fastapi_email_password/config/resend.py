from pydantic import BaseModel, SecretStr


class ResendConfig(BaseModel):
    api_key: SecretStr
    webhook_signing_secret: SecretStr
    base_url: str = "https://api.resend.com"
    timeout_seconds: float = 10.0
    user_agent: str = "FastAPI-EmailPassword/0.1"
