from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Response, status

from vse_po_99.application.interactors.user import (
    DeleteUserAccountInteractor,
    GetUserProfileInteractor,
    UpdateUserProfileInteractor,
)
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import error_responses
from vse_po_99.controllers.api.rest.v1.schemas.user import (
    UserProfileResponse,
    UserProfileUpdateRequest,
)

users_router = APIRouter(
    prefix="/users",
    tags=["users"],
    route_class=DishkaRoute,
    responses={401: error_responses[401], 404: error_responses[404]},
)


@users_router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=UserProfileResponse,
    summary="Получить свой профиль",
)
async def get_me(
    user: CurrentUserDep,
    interactor: FromDishka[GetUserProfileInteractor],
) -> UserProfileResponse:
    profile = await interactor(user.id)
    return UserProfileResponse.from_domain(profile)


@users_router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить свой аккаунт",
    responses={409: error_responses[409]},
)
async def delete_me(
    user: CurrentUserDep,
    response: Response,
    interactor: FromDishka[DeleteUserAccountInteractor],
    settings: FromDishka[Settings],
) -> None:
    await interactor(user.id)
    response.delete_cookie(key=settings.session.cookie_name)


@users_router.patch(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=UserProfileResponse,
    summary="Изменить свой профиль",
    responses={422: error_responses[422]},
)
async def update_me(
    update: UserProfileUpdateRequest,
    user: CurrentUserDep,
    interactor: FromDishka[UpdateUserProfileInteractor],
) -> UserProfileResponse:
    profile = await interactor(
        user.id,
        first_name=update.first_name,
        last_name=update.last_name,
        phone=update.phone,
    )
    return UserProfileResponse.from_domain(profile)
