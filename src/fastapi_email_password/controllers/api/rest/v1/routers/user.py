from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, status

from fastapi_email_password.application.interactors.user import (
    DeleteUserAccountInteractor,
    GetUserProfileInteractor,
    ListUsersInteractor,
    UpdateUserProfileInteractor,
)
from fastapi_email_password.application.interfaces import PublicUrlBuilder
from fastapi_email_password.controllers.api.rest.v1.dependencies.auth import (
    UserSessionDep,
)
from fastapi_email_password.controllers.api.rest.v1.dependencies.pagination import (
    PaginationDep,
)
from fastapi_email_password.controllers.api.rest.v1.schemas.user import (
    UserProfileResponse,
    UserProfileUpdateRequest,
    UserPublicResponse,
)

users_router = APIRouter(
    prefix="/users",
    tags=["users"],
    route_class=DishkaRoute,
)


@users_router.get(
    "/me", status_code=status.HTTP_200_OK, response_model=UserProfileResponse
)
async def get_me(
    user: UserSessionDep,
    interactor: FromDishka[GetUserProfileInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> UserProfileResponse:
    profile = await interactor(user.user_id)
    return UserProfileResponse.from_domain(profile, url_builder)


@users_router.patch(
    "/me", status_code=status.HTTP_200_OK, response_model=UserProfileResponse
)
async def update_me(
    update: UserProfileUpdateRequest,
    user: UserSessionDep,
    interactor: FromDishka[UpdateUserProfileInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> UserProfileResponse:
    profile = await interactor(
        user.user_id,
        first_name=update.first_name,
        last_name=update.last_name,
    )
    return UserProfileResponse.from_domain(profile, url_builder)


@users_router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    user: UserSessionDep,
    interactor: FromDishka[DeleteUserAccountInteractor],
) -> None:
    await interactor(user.user_id)


@users_router.get(
    "", status_code=status.HTTP_200_OK, response_model=list[UserPublicResponse]
)
async def list_users(
    pagination: PaginationDep,
    interactor: FromDishka[ListUsersInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> list[UserPublicResponse]:
    users = await interactor(pagination.limit, pagination.offset)
    return [UserPublicResponse.from_domain(user, url_builder) for user in users]


@users_router.get(
    "/{user_id}", status_code=status.HTTP_200_OK, response_model=UserPublicResponse
)
async def get_user(
    user_id: str,
    interactor: FromDishka[GetUserProfileInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> UserPublicResponse:
    user = await interactor(user_id)
    return UserPublicResponse.from_domain(user, url_builder)
