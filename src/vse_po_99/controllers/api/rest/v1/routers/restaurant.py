from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Path, Query

from vse_po_99.application.dto.restaurant import (
    RestaurantSettingsDto,
)
from vse_po_99.application.interactors.restaurant import (
    GetHomeInteractor,
    GetPublicContentInteractor,
    SaveContentInteractor,
    UpdateRestaurantSettingsInteractor,
)
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    error_responses,
)
from vse_po_99.controllers.api.rest.v1.schemas.restaurant import (
    ContentRequest,
    ContentResponse,
    HomeResponse,
    RestaurantSettingsRequest,
)

restaurant_router = APIRouter(
    tags=["restaurant"], route_class=DishkaRoute, responses=error_responses
)
admin_restaurant_router = APIRouter(
    tags=["restaurant"], route_class=DishkaRoute, responses=error_responses
)


@restaurant_router.get(
    "/home", response_model=HomeResponse, summary="Получить главную страницу"
)
async def home(interactor: FromDishka[GetHomeInteractor]):
    return HomeResponse.model_validate(await interactor(), from_attributes=True)


@restaurant_router.get(
    "/sections/{slug}",
    response_model=ContentResponse,
    summary="Получить раздел по slug",
)
async def section(
    slug: Annotated[str, Path(description="Публичный slug контента.")],
    interactor: FromDishka[GetPublicContentInteractor],
):
    return ContentResponse.model_validate(
        await interactor(slug, page=False), from_attributes=True
    )


@restaurant_router.get(
    "/pages/{slug}", response_model=ContentResponse, summary="Получить страницу по slug"
)
async def page(
    slug: Annotated[str, Path(description="Публичный slug контента.")],
    interactor: FromDishka[GetPublicContentInteractor],
):
    return ContentResponse.model_validate(
        await interactor(slug, page=True), from_attributes=True
    )


@admin_restaurant_router.get(
    "/content",
    response_model=HomeResponse,
    summary="Прочитать административный контент",
)
async def get_content(user: CurrentUserDep, interactor: FromDishka[GetHomeInteractor]):
    return HomeResponse.model_validate(await interactor(user), from_attributes=True)


@admin_restaurant_router.put(
    "/settings",
    response_model=RestaurantSettingsRequest,
    summary="Рассчитать или обновить условия ресторана",
)
async def configure(
    body: RestaurantSettingsRequest,
    user: CurrentUserDep,
    interactor: FromDishka[UpdateRestaurantSettingsInteractor],
    preview: Annotated[
        bool,
        Query(description="Проверить и вернуть новые условия без сохранения."),
    ] = False,
):
    return RestaurantSettingsRequest.model_validate(
        await interactor(
            RestaurantSettingsDto.from_json(body.model_dump(mode="json")),
            user,
            preview=preview,
        ),
        from_attributes=True,
    )


@admin_restaurant_router.post(
    "/content", response_model=ContentResponse, summary="Создать блок контента"
)
@admin_restaurant_router.put(
    "/content/{cid}",
    response_model=ContentResponse,
    summary="Обновить блок контента",
)
async def save_content(
    body: ContentRequest,
    user: CurrentUserDep,
    interactor: FromDishka[SaveContentInteractor],
    cid: UUID | None = None,
):
    return ContentResponse.model_validate(
        await interactor(body.to_dto(cid), user), from_attributes=True
    )
