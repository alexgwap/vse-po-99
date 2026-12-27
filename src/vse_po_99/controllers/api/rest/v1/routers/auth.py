from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Path, Response, status

from vse_po_99.application.interactors.auth import (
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
from vse_po_99.application.interactors.cart import MergeCartInteractor
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
    SessionTokenDep,
    UserSessionDep,
)
from vse_po_99.controllers.api.rest.v1.dependencies.guest_cart import (
    ExistingGuestCartDep,
)
from vse_po_99.controllers.api.rest.v1.dependencies.request_meta import (
    UserAgentDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.auth import (
    ChangePasswordRequest,
    LoginTokenResponse,
    PasswordPolicyResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    SessionResponse,
    SigninRequest,
    VerificationCheckResponse,
    Verify2faRequest,
    VerifyEmailRequest,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    FailureResponse,
    InvalidInputResponse,
    error_responses,
)

password_validation_response = {
    "model": InvalidInputResponse | PasswordPolicyResponse,
    "description": "Ошибка полей запроса или нарушение политики паролей",
}

auth_router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    route_class=DishkaRoute,
)


@auth_router.post(
    "/register",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Зарегистрировать покупателя",
    responses={
        409: {
            "model": FailureResponse,
            "description": "Аккаунт с таким email уже существует",
        },
        422: password_validation_response,
    },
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
        phone=registration.phone,
    )


@auth_router.get(
    "/verify-email/{token}",
    response_model=VerificationCheckResponse,
    summary="Проверить ссылку подтверждения",
    responses={
        400: {
            "model": FailureResponse,
            "description": "Ссылка недействительна или просрочена",
        },
        422: error_responses[422],
    },
)
async def check_verification_token(
    token: Annotated[
        str, Path(description="Одноразовый токен из ссылки подтверждения регистрации.")
    ],
    interactor: FromDishka[CheckVerificationTokenInteractor],
) -> VerificationCheckResponse:
    await interactor(token)
    return VerificationCheckResponse(valid=True)


@auth_router.post(
    "/verify-email",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Подтвердить email при регистрации",
    responses={
        400: {
            "model": FailureResponse,
            "description": "Ссылка недействительна или просрочена",
        },
        422: error_responses[422],
    },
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
    summary="Начать вход по email и паролю",
    responses={
        401: {"model": FailureResponse, "description": "Неверный email или пароль"},
        403: {
            "model": FailureResponse,
            "description": "Email не подтверждён",
        },
        422: error_responses[422],
    },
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
    summary="Войти по коду из письма",
    responses={
        400: {
            "model": FailureResponse,
            "description": "Код или попытка входа недействительны или просрочены",
        },
        422: error_responses[422],
    },
)
async def verify_2fa(
    guest_cart_id: ExistingGuestCartDep,
    merge: FromDishka[MergeCartInteractor],
    verification_2fa: Verify2faRequest,
    user_agent: UserAgentDep,
    response: Response,
    interactor: FromDishka[Verify2faInteractor],
    settings: FromDishka[Settings],
) -> None:
    signed_session = await interactor(
        verification_2fa.login_token, verification_2fa.code, user_agent
    )
    await merge(signed_session, guest_cart_id)
    response.set_cookie(
        key=settings.session.cookie_name,
        value=signed_session,
        max_age=settings.session.ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.session.cookie_secure,
    )


@auth_router.get(
    "/sessions",
    status_code=status.HTTP_200_OK,
    response_model=list[SessionResponse],
    summary="Список активных сессий",
)
async def get_active_sessions(
    user: CurrentUserDep,
    interactor: FromDishka[GetActiveSessionsInteractor],
) -> list[SessionResponse]:
    sessions = await interactor(user)
    return [SessionResponse.from_dto(s) for s in sessions]


@auth_router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Завершить текущую сессию",
)
async def logout(
    signed_session: SessionTokenDep,
    response: Response,
    interactor: FromDishka[LogoutInteractor],
    settings: FromDishka[Settings],
) -> None:
    await interactor(signed_session)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post(
    "/logout-all",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Завершить все сессии",
)
async def logout_all(
    user: UserSessionDep,
    response: Response,
    interactor: FromDishka[LogoutAllInteractor],
    settings: FromDishka[Settings],
) -> None:
    await interactor(user.user_id)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post(
    "/logout-others",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Завершить остальные сессии",
)
async def logout_others(
    user: UserSessionDep,
    signed_session: SessionTokenDep,
    interactor: FromDishka[LogoutAllExceptInteractor],
) -> None:
    await interactor(user.user_id, signed_session)


@auth_router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Запросить ссылку для сброса пароля",
    responses={
        422: error_responses[422],
    },
)
async def request_password_reset(
    reset_request: PasswordResetRequest,
    interactor: FromDishka[RequestPasswordResetInteractor],
) -> None:
    await interactor(reset_request.email)


@auth_router.post(
    "/password-reset/confirm",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Сбросить пароль по ссылке",
    responses={
        400: {
            "model": FailureResponse,
            "description": "Токен недействителен или новый пароль совпадает с текущим",
        },
        422: password_validation_response,
    },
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
    summary="Сменить пароль в текущем аккаунте",
    responses={
        400: {
            "model": FailureResponse,
            "description": "Новый пароль совпадает с текущим",
        },
        401: {"model": FailureResponse, "description": "Требуется действующая сессия"},
        422: password_validation_response,
    },
)
async def change_password(
    password_change: ChangePasswordRequest,
    user: UserSessionDep,
    interactor: FromDishka[ChangePasswordInteractor],
) -> None:
    await interactor(
        user,
        password_change.current_password,
        password_change.new_password,
    )
