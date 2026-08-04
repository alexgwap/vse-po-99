from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, EmailStr

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.session import SessionDto


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str


class VerifyEmailRequest(BaseModel):
    token: str


class VerificationCheckResponse(BaseModel):
    valid: bool


class SigninRequest(BaseModel):
    email: EmailStr
    password: str


class LoginTokenResponse(BaseModel):
    login_token: str


class Verify2faRequest(BaseModel):
    login_token: str
    code: str


class SessionResponse(BaseModel):
    user_id: str
    user_agent: str

    @classmethod
    def from_dto(cls, dto: SessionDto) -> SessionResponse:
        return cls(
            user_id=dto.user_id,
            user_agent=dto.user_agent,
        )


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    token: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
