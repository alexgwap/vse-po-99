from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from fastapi import status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from vse_po_99.application.errors import (
    AccessDeniedError,
    AuthError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidTwoFactorCodeError,
    InvalidVerificationTokenError,
    LoginChallengeExpiredError,
    PasswordPolicyError,
    RestaurantSettingsUnavailableError,
    SamePasswordError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from vse_po_99.domain.errors import RuleCode, RuleError
from vse_po_99.infrastructure.asgi import route_template

if TYPE_CHECKING:
    from fastapi import FastAPI, Request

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


async def _handle_auth_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AuthError):
        raise exc
    status_code = _STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    detail = _DETAIL_MAP.get(type(exc), "Authentication error.")
    logger.info("Auth error %s -> %d", type(exc).__name__, status_code)
    return JSONResponse(status_code=status_code, content={"detail": detail})


async def _handle_access_denied(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AccessDeniedError):
        raise exc
    logger.warning("Access denied error surfaced to client")
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={"detail": "You do not have access to this resource."},
    )


async def _handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    # Never include raw paths, SQL parameters or arbitrary request values.
    logger.error(
        "Unhandled %s on %s %s",
        type(exc).__name__,
        request.method,
        route_template(request.scope, default="-"),
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )


async def restaurant_settings_unavailable(_: Request, __: Exception) -> JSONResponse:
    logger.warning("Restaurant settings cache could not be invalidated")
    return JSONResponse(
        {"detail": "restaurant_settings_unavailable"},
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
    )


_RULE_STATUS: dict[RuleCode, int] = {
    RuleCode.BROWSER_REQUIRED: status.HTTP_401_UNAUTHORIZED,
    RuleCode.INACTIVE_SESSION: status.HTTP_401_UNAUTHORIZED,
    RuleCode.LOGIN_REQUIRED: status.HTTP_401_UNAUTHORIZED,
    RuleCode.ADMIN_REQUIRED: status.HTTP_403_FORBIDDEN,
    RuleCode.INVALID_PASSWORD: status.HTTP_403_FORBIDDEN,
    RuleCode.STAFF_REQUIRED: status.HTTP_403_FORBIDDEN,
    RuleCode.ADDRESS_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    RuleCode.NOT_FOUND: status.HTTP_404_NOT_FOUND,
    RuleCode.CLOSED: status.HTTP_409_CONFLICT,
    RuleCode.IDEMPOTENCY_CONFLICT: status.HTTP_409_CONFLICT,
    RuleCode.INVALID_ACTION: status.HTTP_409_CONFLICT,
    RuleCode.LAST_ADMIN: status.HTTP_409_CONFLICT,
    RuleCode.PREORDER_TIME_EXPIRED: status.HTTP_409_CONFLICT,
    RuleCode.STALE_VERSION: status.HTTP_409_CONFLICT,
    RuleCode.UNAVAILABLE: status.HTTP_409_CONFLICT,
    RuleCode.PHOTO_SIZE: status.HTTP_413_CONTENT_TOO_LARGE,
    RuleCode.ADDRESS_MISMATCH: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.AGREEMENT_REQUIRED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.ALREADY_DISPATCHED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.CASH_CHOICE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.CHOOSE_ONE_TARIFF: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.CONFLICTING_RECEIVE_TIME: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.CONSENT_REQUIRED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.DUPLICATE_PART: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.DUPLICATE_PRODUCT: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.EMPTY_BUNDLE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INSUFFICIENT_CASH: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_CODE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_DISCOUNT: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_HOURS: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_ITEMS: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_KIND: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_PARTS: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_PAYMENT: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_PERIOD: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_PHOTO: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_PORTIONS: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.INVALID_WEEK: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.MANUAL_ADDRESS_REQUIRED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.MINIMUM: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.NESTED_BUNDLE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.OUTSIDE_HORIZON: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.OUTSIDE_HOURS: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.PAYMENT_REQUIRED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.PHOTO_OR_ARCHIVE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.PICKUP_HAS_NO_FEE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.PREORDER_ONLY: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.REASON_REQUIRED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.SIMPLE_WITH_PARTS: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.TARIFF_REQUIRED: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.UNEXPECTED_CASH: status.HTTP_422_UNPROCESSABLE_CONTENT,
    RuleCode.MEDIA_UNAVAILABLE: status.HTTP_503_SERVICE_UNAVAILABLE,
}


async def rule_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RuleError):
        raise exc
    return JSONResponse({"detail": exc.code.value}, status_code=_RULE_STATUS[exc.code])


async def password_error(request, exc):
    return JSONResponse(
        {"detail": "password_policy", "violations": exc.violations}, status_code=422
    )


async def conflict(request, exc):
    return JSONResponse({"detail": "constraint_conflict"}, status_code=409)


async def validation(request, exc):
    return JSONResponse(
        {
            "detail": [
                {"loc": list(item["loc"]), "type": item["type"]}
                for item in exc.errors()
            ]
        },
        status_code=422,
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AuthError, _handle_auth_error)
    app.add_exception_handler(AccessDeniedError, _handle_access_denied)
    app.add_exception_handler(RuleError, rule_error)
    app.add_exception_handler(PasswordPolicyError, password_error)
    app.add_exception_handler(
        RestaurantSettingsUnavailableError, restaurant_settings_unavailable
    )
    app.add_exception_handler(IntegrityError, conflict)
    app.add_exception_handler(RequestValidationError, validation)
    app.add_exception_handler(Exception, _handle_unexpected)
