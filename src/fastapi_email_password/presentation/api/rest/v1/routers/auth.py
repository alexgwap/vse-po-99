from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, Response, status

from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.services.auth import AuthService
from fastapi_email_password.config.settings import Settings
from fastapi_email_password.presentation.api.rest.v1.dependencies import (
    get_user_agent as get_user_agent_module,
)
from fastapi_email_password.presentation.api.rest.v1.dependencies.auth import (
    get_session_token,
    get_user,
)
from fastapi_email_password.presentation.api.rest.v1.dependencies.rate_limit import (
    rate_limit,
)
from fastapi_email_password.presentation.api.rest.v1.schemas.auth import (
    ChangePasswordRequest,
    LoginTokenResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    SessionResponse,
    SigninRequest,
    SignupRequest,
    Verify2faRequest,
    VerifyEmailRequest,
)

auth_router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    route_class=DishkaRoute,
)


@auth_router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    dependencies=[rate_limit("auth_signup", 5, 60)],
)
async def signup(body: SignupRequest, service: FromDishka[AuthService]) -> None:
    await service.signup(body.email, body.password)


@auth_router.get(
    "/verify-email/{token}",
    dependencies=[rate_limit("auth_verify_email_check", 10, 60)],
)
async def check_verification_token(
    token: str, service: FromDishka[AuthService]
) -> dict[str, bool]:
    await service.check_verification_token(token)
    return {"valid": True}


@auth_router.post(
    "/verify-email",
    dependencies=[rate_limit("auth_verify_email", 10, 60)],
)
async def verify_email(
    body: VerifyEmailRequest, service: FromDishka[AuthService]
) -> None:
    await service.verify_email(body.token)


@auth_router.post(
    "/signin",
    dependencies=[rate_limit("auth_signin", 5, 60)],
)
async def signin(
    body: SigninRequest, service: FromDishka[AuthService]
) -> LoginTokenResponse:
    login_token = await service.signin(body.email, body.password)
    return LoginTokenResponse(login_token=login_token)


@auth_router.post(
    "/2fa/verify",
    dependencies=[rate_limit("auth_2fa_verify", 5, 60)],
)
async def verify_2fa(
    body: Verify2faRequest,
    response: Response,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
    user_agent: Annotated[str, Depends(get_user_agent_module.get_user_agent)],
) -> None:
    signed_session = await service.verify_2fa(body.login_token, body.code, user_agent)
    response.set_cookie(
        key=settings.session.cookie_name,
        value=signed_session,
        max_age=settings.session.ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.session.cookie_secure,
    )


@auth_router.get("/sessions")
async def get_active_sessions(
    service: FromDishka[AuthService],
    user: Annotated[SessionDto, Depends(get_user)],
) -> list[SessionResponse]:
    sessions = await service.get_active_sessions(user.user_id)
    return [SessionResponse.from_dto(s) for s in sessions]


@auth_router.post("/logout")
async def logout(
    response: Response,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
    signed_session: Annotated[str, Depends(get_session_token)],
) -> None:
    await service.logout(signed_session)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/logout-all")
async def logout_all(
    service: FromDishka[AuthService],
    response: Response,
    settings: FromDishka[Settings],
    user: Annotated[SessionDto, Depends(get_user)],
) -> None:
    await service.logout_all(user.user_id)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/logout-others")
async def logout_others(
    service: FromDishka[AuthService],
    user: Annotated[SessionDto, Depends(get_user)],
    signed_session: Annotated[str, Depends(get_session_token)],
) -> None:
    await service.logout_all_except(user.user_id, signed_session)


@auth_router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[rate_limit("auth_password_reset_request", 3, 60)],
)
async def request_password_reset(
    body: PasswordResetRequest, service: FromDishka[AuthService]
) -> None:
    await service.request_password_reset(body.email)


@auth_router.post(
    "/password-reset/confirm",
    dependencies=[rate_limit("auth_password_reset_confirm", 5, 60)],
)
async def reset_password(
    body: PasswordResetConfirmRequest,
    response: Response,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
) -> None:
    await service.reset_password(body.token, body.new_password)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post(
    "/password/change",
    dependencies=[rate_limit("auth_password_change", 5, 60)],
)
async def change_password(
    body: ChangePasswordRequest,
    service: FromDishka[AuthService],
    user: Annotated[SessionDto, Depends(get_user)],
    signed_session: Annotated[str, Depends(get_session_token)],
) -> None:
    await service.change_password(
        user.user_id,
        body.current_password,
        body.new_password,
        signed_session,
    )
