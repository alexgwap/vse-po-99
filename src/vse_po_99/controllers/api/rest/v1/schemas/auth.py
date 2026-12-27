from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, EmailStr, Field

from vse_po_99.controllers.api.rest.v1.schemas.common import Phone

if TYPE_CHECKING:
    from vse_po_99.application.dto.session import SessionDto


class RegisterRequest(BaseModel):
    """
    Данные для регистрации покупателя. Подтверждение адреса выполняется по ссылке из
    письма.
    """

    model_config = {"extra": "forbid"}
    email: EmailStr = Field(
        description="Адрес для входа и подтверждения регистрации.",
        examples=["customer@example.org"],
    )
    password: str = Field(
        description="Пароль нового аккаунта. Проверяется политикой паролей сервиса."
    )
    first_name: str = Field(description="Имя покупателя.", examples=["Анна"])
    last_name: str = Field(description="Фамилия покупателя.", examples=["Иванова"])
    phone: Phone | None = Field(
        None, description="Телефон покупателя. При регистрации его можно не указывать."
    )


class VerifyEmailRequest(BaseModel):
    """Подтверждение адреса электронной почты после регистрации."""

    token: str = Field(
        description="Одноразовый токен из ссылки в письме о регистрации."
    )


class VerificationCheckResponse(BaseModel):
    """Результат предварительной проверки токена регистрации."""

    valid: bool = Field(
        description=(
            "При успехе всегда true. Недействительный или просроченный токен "
            "даёт 400. Сама проверка не подтверждает email."
        )
    )


class SigninRequest(BaseModel):
    """Первый шаг входа с email и паролем."""

    email: EmailStr = Field(
        description="Адрес подтверждённого аккаунта.", examples=["customer@example.org"]
    )
    password: str = Field(description="Текущий пароль аккаунта.")


class LoginTokenResponse(BaseModel):
    """Переход ко второму шагу входа. На этом этапе сессия ещё не создана."""

    login_token: str = Field(
        description=(
            "Непрозрачный идентификатор попытки входа. Передайте его вместе с кодом "
            "из письма."
        )
    )


class Verify2faRequest(BaseModel):
    """Второй шаг входа. После успешной проверки сервер устанавливает cookie сессии."""

    login_token: str = Field(
        description="Идентификатор попытки входа из ответа POST /auth/login."
    )
    code: str = Field(
        description="Одноразовый код из письма. Передавайте строкой с ведущими нулями."
    )


class SessionResponse(BaseModel):
    """Сведения об активной сессии без её идентификатора."""

    user_id: str = Field(description="Идентификатор владельца сессии.")
    user_agent: str = Field(description="Значение User-Agent, сохранённое при входе.")

    @classmethod
    def from_dto(cls, dto: SessionDto) -> SessionResponse:
        return cls(
            user_id=dto.user_id,
            user_agent=dto.user_agent,
        )


class PasswordResetRequest(BaseModel):
    """
    Запрос ссылки для сброса пароля. Успешный ответ не раскрывает наличие аккаунта.
    """

    email: EmailStr = Field(
        description="Адрес для отправки ссылки восстановления.",
        examples=["customer@example.org"],
    )


class PasswordResetConfirmRequest(BaseModel):
    """Смена пароля по одноразовой ссылке восстановления."""

    token: str = Field(description="Одноразовый токен из письма о сбросе пароля.")
    new_password: str = Field(
        description="Новый пароль. Проверяется политикой паролей сервиса."
    )


class ChangePasswordRequest(BaseModel):
    """Смена пароля после входа. Текущая сессия сохраняется."""

    current_password: str = Field(
        description="Действующий пароль для подтверждения операции."
    )
    new_password: str = Field(
        description=(
            "Новый пароль. Должен отличаться от действующего и пройти проверку "
            "политики паролей."
        )
    )


class PasswordPolicyResponse(BaseModel):
    """Пароль не прошёл проверку политики безопасности."""

    detail: Literal["password_policy"] = Field(
        description="Код ошибки при отклонении нового пароля."
    )
    violations: list[str] = Field(
        description="Перечень нарушенных требований к новому паролю."
    )
