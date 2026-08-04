import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from fastapi_email_password.application.errors import (
    AccessDeniedError,
    AuthError,
    EmailNotVerifiedError,
    FileTooLargeError,
    InvalidContentTypeError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidTwoFactorCodeError,
    InvalidVerificationTokenError,
    LoginChallengeExpiredError,
    PhotoNotFoundError,
    PhotoOwnerNotFoundError,
    SamePasswordError,
    UploadError,
    UploadForbiddenError,
    UploadIntentNotFoundError,
    UploadObjectMissingError,
    UserAlreadyExistsError,
    UserNotFoundError,
)

logger = logging.getLogger(__name__)

_STATUS_MAP: dict[type[AuthError], int] = {
    UserAlreadyExistsError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    EmailNotVerifiedError: status.HTTP_403_FORBIDDEN,
    InvalidVerificationTokenError: status.HTTP_400_BAD_REQUEST,
    SamePasswordError: status.HTTP_400_BAD_REQUEST,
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
    SamePasswordError: "Password can not be the same",
}


_UPLOAD_STATUS_MAP: dict[type[UploadError], int] = {
    InvalidContentTypeError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    FileTooLargeError: status.HTTP_413_CONTENT_TOO_LARGE,
    UploadIntentNotFoundError: status.HTTP_400_BAD_REQUEST,
    UploadForbiddenError: status.HTTP_403_FORBIDDEN,
    UploadObjectMissingError: status.HTTP_400_BAD_REQUEST,
    PhotoOwnerNotFoundError: status.HTTP_404_NOT_FOUND,
    PhotoNotFoundError: status.HTTP_404_NOT_FOUND,
}

_UPLOAD_DETAIL_MAP: dict[type[UploadError], str] = {
    InvalidContentTypeError: "Unsupported image content type.",
    FileTooLargeError: "File exceeds the maximum allowed size.",
    UploadIntentNotFoundError: "Invalid or expired upload.",
    UploadForbiddenError: "You may not complete this upload.",
    UploadObjectMissingError: "No file was uploaded for this key.",
    PhotoOwnerNotFoundError: "The target for this photo no longer exists.",
    PhotoNotFoundError: "No photo is attached.",
}


async def _handle_auth_error(_: Request, exc: AuthError) -> JSONResponse:
    status_code = _STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    detail = _DETAIL_MAP.get(type(exc), "Authentication error.")
    logger.info("Auth error %s -> %d", type(exc).__name__, status_code)
    return JSONResponse(status_code=status_code, content={"detail": detail})


async def _handle_upload_error(_: Request, exc: UploadError) -> JSONResponse:
    status_code = _UPLOAD_STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    detail = _UPLOAD_DETAIL_MAP.get(type(exc), "Upload error.")
    logger.info("Upload error %s -> %d", type(exc).__name__, status_code)
    return JSONResponse(status_code=status_code, content={"detail": detail})


async def _handle_access_denied(_: Request, exc: AccessDeniedError) -> JSONResponse:
    logger.warning("Access denied error surfaced to client")
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={"detail": "You do not have access to this resource."},
    )


async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    # Last-resort handler: log the full traceback (server-side only) and return
    # an opaque 500 so internal details never leak to the client.
    logger.error(
        "Unhandled exception on %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AuthError, _handle_auth_error)  # type: ignore[arg-type]
    app.add_exception_handler(UploadError, _handle_upload_error)  # type: ignore[arg-type]
    app.add_exception_handler(AccessDeniedError, _handle_access_denied)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _handle_unexpected)
