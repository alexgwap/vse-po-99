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


async def _handle_auth_error(_: Request, exc: AuthError) -> JSONResponse:
    status_code = _STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    detail = exc.__doc__ or "Authentication error"
    return JSONResponse(status_code=status_code, content={"detail": detail.strip()})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AuthError, _handle_auth_error)  # type: ignore[arg-type]
