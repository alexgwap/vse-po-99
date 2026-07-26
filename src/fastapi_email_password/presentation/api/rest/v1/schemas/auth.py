from __future__ import annotations

from pydantic import BaseModel, EmailStr

from fastapi_email_password.application.dto.session import SessionDto


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class VerifyEmailRequest(BaseModel):
    token: str


class SigninRequest(BaseModel):
    email: EmailStr
    password: str


class LoginTokenResponse(BaseModel):
    login_token: str


class Verify2faRequest(BaseModel):
    login_token: str
    code: str


class SessionResponse(BaseModel):
    session_id: str
    user_id: int
    email: str
    user_agent: str

    @classmethod
    def from_dto(cls, dto: SessionDto) -> SessionResponse:
        return cls(
            session_id=dto.session_id,
            user_id=dto.user_id,
            email=dto.email,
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
