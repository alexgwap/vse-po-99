from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from vse_po_99.controllers.api.rest.v1.schemas.common import Phone
from vse_po_99.domain.access import Role

if TYPE_CHECKING:
    from vse_po_99.domain.user import User


class UserProfileResponse(BaseModel):
    """Профиль текущего пользователя."""

    id: str = Field(description="Идентификатор аккаунта.")
    email: str = Field(
        description="Текущий адрес электронной почты.",
        examples=["customer@example.org"],
    )
    first_name: str = Field(description="Имя пользователя.", examples=["Анна"])
    last_name: str = Field(description="Фамилия пользователя.", examples=["Иванова"])
    is_verified: bool = Field(description="Подтверждён ли email.")
    phone: str | None = Field(
        description="Телефон в формате +7 и десять цифр. null, если телефон не указан.",
        examples=["+79001234567"],
    )
    role: Role = Field(description="Текущая роль аккаунта.", examples=["CUSTOMER"])

    @classmethod
    def from_domain(cls, user: User) -> UserProfileResponse:
        return cls(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            is_verified=user.is_verified,
            phone=user.phone,
            role=user.role,
        )


class UserProfileUpdateRequest(BaseModel):
    """Частичное обновление профиля текущего пользователя."""

    model_config = ConfigDict(extra="forbid")
    first_name: str | None = Field(
        None,
        description="Новое имя. Пропущенное поле сохраняет текущее значение.",
        examples=["Анна"],
    )
    last_name: str | None = Field(
        None,
        description="Новая фамилия. Пропущенное поле сохраняет текущее значение.",
        examples=["Иванова"],
    )
    phone: Phone | None = Field(
        None, description="Новый телефон. Пропущенное поле сохраняет текущий номер."
    )
