from typing import Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    model_validator,
)

from vse_po_99.controllers.api.rest.v1.schemas.common import (
    Phone,
    RequestModel,
)
from vse_po_99.domain.access import Role


class ChangeAccessRequest(RequestModel):
    """Изменение роли и блокировки аккаунта сотрудником с правами администратора."""

    role: Role = Field(
        description="Единственная роль аккаунта после изменения.", examples=["OPERATOR"]
    )
    blocked: bool = Field(
        description=(
            "Блокирует вход и отзывает ранее выданный доступ при изменении прав."
        )
    )
    reason: str = Field(
        description="Причина изменения прав для административного журнала.",
        examples=["Назначение на смену"],
    )


class UpdateAccountProfileRequest(RequestModel):
    """Частичное обновление профиля администратором."""

    first_name: str | None = Field(None, description="Новое имя.")
    last_name: str | None = Field(None, description="Новая фамилия.")
    phone: Phone | None = Field(None, description="Новый телефон.")
    email: EmailStr | None = Field(None, description="Новый email для входа.")

    @model_validator(mode="after")
    def require_profile_field(self) -> Self:
        if all(
            value is None
            for value in (self.first_name, self.last_name, self.phone, self.email)
        ):
            raise ValueError("Provide at least one profile field")
        return self


class UpdateContactRequest(RequestModel):
    """Обновление телефона текущего пользователя."""

    phone: Phone = Field(description="Новый номер для связи.")


class ChangeEmailRequest(BaseModel):
    """Запрос кода для смены адреса электронной почты."""

    email: EmailStr = Field(
        description="Новый адрес. На него отправляется код подтверждения.",
        examples=["new@example.org"],
    )
    password: str = Field(description="Текущий пароль для подтверждения личности.")


class VerifyEmailRequest(RequestModel):
    """Подтверждение смены email кодом с нового адреса."""

    code: str = Field(
        pattern="^[0-9]{6}$",
        description=(
            "Шестизначный код из письма. Передаётся строкой, чтобы сохранить ведущие "
            "нули."
        ),
    )


class PreferencesSchema(RequestModel):
    """Предпочтения рабочего интерфейса сотрудника."""

    workspace: Literal["operator", "kitchen", "delivery"] = Field(
        description=(
            "Экран, который клиент открывает первым. Предпочтение не изменяет права "
            "доступа."
        ),
        examples=["kitchen"],
    )
    notifications: list[
        Literal[
            "created",
            "confirm",
            "cook",
            "ready",
            "dispatch",
            "complete",
            "issue",
            "cancel",
            "edit",
        ]
    ] = Field(
        description="Действия по заказу, о которых интерфейс должен уведомлять.",
        examples=[["created", "ready"]],
    )
    sound: bool = Field(
        description="Разрешает звуковые уведомления для выбранных событий."
    )


class AccessResponse(BaseModel):
    """Текущая роль и состояние блокировки аккаунта."""

    role: str = Field(description="Текущая роль аккаунта.", examples=["CHEF"])
    blocked: bool = Field(description="Признак блокировки аккаунта.")


class AccountResponse(AccessResponse):
    """Карточка аккаунта в административном списке."""

    id: UUID = Field(description="UUID пользователя.")
    email: str = Field(
        description="Текущий адрес электронной почты.",
        examples=["customer@example.org"],
    )
    first_name: str = Field(description="Имя пользователя.", examples=["Анна"])
    last_name: str = Field(description="Фамилия пользователя.", examples=["Иванова"])
    phone: str | None = Field(description="Телефон пользователя в формате +7.")
    is_verified: bool = Field(description="Статус подтверждения аккаунта.")


class ContactInfoResponse(BaseModel):
    """Контактные данные текущего пользователя."""

    phone: str | None = Field(
        description="Телефон в формате +7 и десять цифр. null, если телефон не указан.",
        examples=["+79001234567"],
    )
    email: str = Field(
        description="Текущий адрес электронной почты.",
        examples=["customer@example.org"],
    )
    role: str = Field(description="Текущая роль аккаунта.", examples=["CUSTOMER"])
