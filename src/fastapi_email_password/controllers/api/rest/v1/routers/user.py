from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, status

from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.interactors.user import (
    DeleteUserAccountInteractor,
    GetUserProfileInteractor,
    UpdateUserProfileInteractor,
)
from fastapi_email_password.application.interfaces import PublicUrlBuilder
from fastapi_email_password.controllers.api.rest.v1.dependencies.auth import get_user
from fastapi_email_password.controllers.api.rest.v1.schemas.user import (
    UserProfileResponse,
    UserProfileUpdateRequest,
)

users_router = APIRouter(
    prefix="/users",
    tags=["users"],
    route_class=DishkaRoute,
)


@users_router.get("/me")
async def get_me(
    interactor: FromDishka[GetUserProfileInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
    user: Annotated[SessionDto, Depends(get_user)],
) -> UserProfileResponse:
    profile = await interactor(user.user_id)
    return UserProfileResponse.from_domain(profile, url_builder)


@users_router.patch("/me")
async def update_me(
    body: UserProfileUpdateRequest,
    interactor: FromDishka[UpdateUserProfileInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
    user: Annotated[SessionDto, Depends(get_user)],
) -> UserProfileResponse:
    profile = await interactor(
        user.user_id,
        first_name=body.first_name,
        last_name=body.last_name,
    )
    return UserProfileResponse.from_domain(profile, url_builder)


@users_router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    interactor: FromDishka[DeleteUserAccountInteractor],
    user: Annotated[SessionDto, Depends(get_user)],
) -> None:
    await interactor(user.user_id)
