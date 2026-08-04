from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Response, status

from fastapi_email_password.application.interactors.auth import (
    ChangePasswordInteractor,
    CheckVerificationTokenInteractor,
    GetActiveSessionsInteractor,
    LoginInteractor,
    LogoutAllExceptInteractor,
    LogoutAllInteractor,
    LogoutInteractor,
    RegisterInteractor,
    RequestPasswordResetInteractor,
    ResetPasswordInteractor,
    Verify2faInteractor,
    VerifyEmailInteractor,
)
from fastapi_email_password.config.settings import Settings
from fastapi_email_password.controllers.api.rest.v1.dependencies.auth import (
    SessionTokenDep,
    UserSessionDep,
)
from fastapi_email_password.controllers.api.rest.v1.dependencies.rate_limit import (
    rate_limit,
)
from fastapi_email_password.controllers.api.rest.v1.dependencies.request_meta import (
    UserAgentDep,
)
from fastapi_email_password.controllers.api.rest.v1.schemas.auth import (
    ChangePasswordRequest,
    LoginTokenResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    SessionResponse,
    SigninRequest,
    VerificationCheckResponse,
    Verify2faRequest,
    VerifyEmailRequest,
)

auth_router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    route_class=DishkaRoute,
)


@auth_router.post(
    "/register",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[rate_limit("auth_signup", 5, 60)],
)
async def register(
    registration: RegisterRequest,
    interactor: FromDishka[RegisterInteractor],
) -> None:
    await interactor(
        registration.email,
        registration.password,
        registration.first_name,
        registration.last_name,
    )


@auth_router.get(
    "/verify-email/{token}",
    response_model=VerificationCheckResponse,
    dependencies=[rate_limit("auth_verify_email_check", 10, 60)],
)
async def check_verification_token(
    token: str,
    interactor: FromDishka[CheckVerificationTokenInteractor],
) -> VerificationCheckResponse:
    await interactor(token)
    return VerificationCheckResponse(valid=True)


@auth_router.post(
    "/verify-email",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[rate_limit("auth_verify_email", 10, 60)],
)
async def verify_email(
    verification: VerifyEmailRequest,
    interactor: FromDishka[VerifyEmailInteractor],
) -> None:
    await interactor(verification.token)


@auth_router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=LoginTokenResponse,
    dependencies=[rate_limit("auth_login", 5, 60)],
)
async def login(
    credentials: SigninRequest,
    interactor: FromDishka[LoginInteractor],
) -> LoginTokenResponse:
    login_token = await interactor(credentials.email, credentials.password)
    return LoginTokenResponse(login_token=login_token)


@auth_router.post(
    "/2fa/verify",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[rate_limit("auth_2fa_verify", 5, 60)],
)
async def verify_2fa(
    verification_2fa: Verify2faRequest,
    user_agent: UserAgentDep,
    response: Response,
    interactor: FromDishka[Verify2faInteractor],
    settings: FromDishka[Settings],
) -> None:
    signed_session = await interactor(
        verification_2fa.login_token, verification_2fa.code, user_agent
    )
    response.set_cookie(
        key=settings.session.cookie_name,
        value=signed_session,
        max_age=settings.session.ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.session.cookie_secure,
    )


@auth_router.get(
    "/sessions", status_code=status.HTTP_200_OK, response_model=list[SessionResponse]
)
async def get_active_sessions(
    user: UserSessionDep,
    interactor: FromDishka[GetActiveSessionsInteractor],
) -> list[SessionResponse]:
    sessions = await interactor(user.user_id)
    return [SessionResponse.from_dto(s) for s in sessions]


@auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    signed_session: SessionTokenDep,
    response: Response,
    interactor: FromDishka[LogoutInteractor],
    settings: FromDishka[Settings],
) -> None:
    await interactor(signed_session)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(
    user: UserSessionDep,
    response: Response,
    interactor: FromDishka[LogoutAllInteractor],
    settings: FromDishka[Settings],
) -> None:
    await interactor(user.user_id)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/logout-others", status_code=status.HTTP_204_NO_CONTENT)
async def logout_others(
    user: UserSessionDep,
    signed_session: SessionTokenDep,
    interactor: FromDishka[LogoutAllExceptInteractor],
) -> None:
    await interactor(user.user_id, signed_session)


@auth_router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[rate_limit("auth_password_reset_request", 3, 60)],
)
async def request_password_reset(
    reset_request: PasswordResetRequest,
    interactor: FromDishka[RequestPasswordResetInteractor],
) -> None:
    await interactor(reset_request.email)


@auth_router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[rate_limit("auth_password_reset_confirm", 5, 60)],
)
async def reset_password(
    reset_confirmation: PasswordResetConfirmRequest,
    response: Response,
    interactor: FromDishka[ResetPasswordInteractor],
    settings: FromDishka[Settings],
) -> None:
    await interactor(reset_confirmation.token, reset_confirmation.new_password)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post(
    "/password/change",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[rate_limit("auth_password_change", 5, 60)],
)
async def change_password(
    password_change: ChangePasswordRequest,
    user: UserSessionDep,
    signed_session: SessionTokenDep,
    interactor: FromDishka[ChangePasswordInteractor],
) -> None:
    await interactor(
        user.user_id,
        password_change.current_password,
        password_change.new_password,
        signed_session,
    )
