from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from fastapi_email_password.application.services.errors import (
    AuthError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidTwoFactorCodeError,
    InvalidVerificationTokenError,
    LoginChallengeExpiredError,
    UserAlreadyExistsError,
    UserNotFoundError,
)

_STATUS_MAP: dict[type[AuthError], int] = {
    UserAlreadyExistsError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    EmailNotVerifiedError: status.HTTP_403_FORBIDDEN,
    InvalidVerificationTokenError: status.HTTP_400_BAD_REQUEST,
    InvalidResetTokenError: status.HTTP_400_BAD_REQUEST,
    LoginChallengeExpiredError: status.HTTP_400_BAD_REQUEST,
    InvalidTwoFactorCodeError: status.HTTP_400_BAD_REQUEST,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
}

_DETAIL_MAP: dict[type[AuthError], str] = {
    UserAlreadyExistsError: "An account with this email already exists.",
    InvalidCredentialsError: "Invalid email or password.",
    EmailNotVerifiedError: (
        "Email address not verified. A new confirmation email has been sent."
    ),
    InvalidVerificationTokenError: "Invalid or expired verification token.",
    InvalidResetTokenError: "Invalid or expired password reset token.",
    LoginChallengeExpiredError: "Login session expired. Please sign in again.",
    InvalidTwoFactorCodeError: "Invalid or expired two-factor code.",
    UserNotFoundError: "User not found.",
}


async def _handle_auth_error(_: Request, exc: AuthError) -> JSONResponse:
    status_code = _STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    detail = _DETAIL_MAP.get(type(exc), "Authentication error.")
    return JSONResponse(status_code=status_code, content={"detail": detail})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AuthError, _handle_auth_error)  # type: ignore[arg-type]
