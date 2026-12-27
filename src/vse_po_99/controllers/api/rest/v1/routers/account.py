from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Path, Query

from vse_po_99.application.dto.account import (
    AccountProfileUpdateDto,
    ChangeAccessDto,
    ChangeEmailDto,
    ContactDto,
    PreferencesDto,
    VerifyEmailDto,
)
from vse_po_99.application.interactors.account import (
    ChangeAccessInteractor,
    ConfirmEmailChangeInteractor,
    GetContactInteractor,
    GetPreferencesInteractor,
    ListAccountsInteractor,
    RequestEmailChangeInteractor,
    UpdateAccountProfileInteractor,
    UpdateContactInteractor,
    UpdatePreferencesInteractor,
)
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.account import (
    AccessResponse,
    AccountResponse,
    ChangeAccessRequest,
    ChangeEmailRequest,
    ContactInfoResponse,
    PreferencesSchema,
    UpdateAccountProfileRequest,
    UpdateContactRequest,
    VerifyEmailRequest,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    error_responses,
)

account_router = APIRouter(
    tags=["account"], route_class=DishkaRoute, responses=error_responses
)
admin_account_router = APIRouter(
    tags=["account"], route_class=DishkaRoute, responses=error_responses
)


@admin_account_router.get(
    "/users", response_model=list[AccountResponse], summary="Список аккаунтов"
)
async def directory(
    user: CurrentUserDep,
    interactor: FromDishka[ListAccountsInteractor],
    offset: int = Query(0, ge=0, description="Число пропущенных аккаунтов."),
):
    return [
        AccountResponse.model_validate(item, from_attributes=True)
        for item in await interactor(offset, user)
    ]


@admin_account_router.put(
    "/users/{uid}",
    response_model=AccessResponse,
    summary="Изменить права аккаунта",
)
async def change_access(
    uid: Annotated[UUID, Path(description="Аккаунт, чьи права изменяются.")],
    body: ChangeAccessRequest,
    user: CurrentUserDep,
    interactor: FromDishka[ChangeAccessInteractor],
):
    return AccessResponse.model_validate(
        await interactor(ChangeAccessDto(id=str(uid), **body.model_dump()), user),
        from_attributes=True,
    )


@admin_account_router.patch(
    "/users/{uid}",
    response_model=AccountResponse,
    summary="Изменить профиль пользователя",
)
async def update_profile(
    uid: Annotated[UUID, Path(description="Аккаунт, чей профиль изменяется.")],
    body: UpdateAccountProfileRequest,
    user: CurrentUserDep,
    interactor: FromDishka[UpdateAccountProfileInteractor],
) -> AccountResponse:
    account = await interactor(
        str(uid), AccountProfileUpdateDto(**body.model_dump()), user
    )
    return AccountResponse.model_validate(account, from_attributes=True)


@account_router.get(
    "/me/contact", response_model=ContactInfoResponse, summary="Получить свои контакты"
)
async def contact(user: CurrentUserDep, interactor: FromDishka[GetContactInteractor]):
    return ContactInfoResponse.model_validate(
        await interactor(user), from_attributes=True
    )


@account_router.put(
    "/me/contact", response_model=ContactInfoResponse, summary="Обновить свой телефон"
)
async def phone(
    body: UpdateContactRequest,
    user: CurrentUserDep,
    interactor: FromDishka[UpdateContactInteractor],
):
    return ContactInfoResponse.model_validate(
        await interactor(ContactDto(**body.model_dump()), user), from_attributes=True
    )


@account_router.post(
    "/me/email",
    status_code=202,
    summary="Запросить смену email",
)
async def email(
    body: ChangeEmailRequest,
    user: CurrentUserDep,
    interactor: FromDishka[RequestEmailChangeInteractor],
):
    await interactor(ChangeEmailDto(**body.model_dump()), user)


@account_router.post(
    "/me/email/verify",
    status_code=204,
    summary="Подтвердить смену email",
)
async def verify_contact(
    body: VerifyEmailRequest,
    user: CurrentUserDep,
    interactor: FromDishka[ConfirmEmailChangeInteractor],
):
    await interactor(VerifyEmailDto(**body.model_dump()), user)


@account_router.get(
    "/me/preferences",
    response_model=PreferencesSchema,
    summary="Прочитать рабочие настройки",
)
async def preferences(
    user: CurrentUserDep, interactor: FromDishka[GetPreferencesInteractor]
):
    return PreferencesSchema.model_validate(
        await interactor(user), from_attributes=True
    )


@account_router.put(
    "/me/preferences",
    response_model=PreferencesSchema,
    summary="Сохранить рабочие настройки",
)
async def update_preferences(
    body: PreferencesSchema,
    user: CurrentUserDep,
    interactor: FromDishka[UpdatePreferencesInteractor],
):
    return PreferencesSchema.model_validate(
        await interactor(PreferencesDto(**body.model_dump()), user),
        from_attributes=True,
    )
