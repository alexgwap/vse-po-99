from pydantic import BaseModel, EmailStr, SecretStr


class ResendConfig(BaseModel):
    api_key: SecretStr
    sender_email: EmailStr = "onboarding@resend.dev"
    sender_name: str = "Acme"
