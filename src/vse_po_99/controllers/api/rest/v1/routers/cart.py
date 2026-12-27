from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Path, Query

from vse_po_99.application.dto.cart import CartItemDto, FavoriteDto
from vse_po_99.application.interactors.cart import (
    GetCartInteractor,
    GetFavoritesInteractor,
    RepeatOrderInteractor,
    SetCartItemInteractor,
    SetFavoriteInteractor,
)
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
    OptionalUserDep,
)
from vse_po_99.controllers.api.rest.v1.dependencies.guest_cart import (
    ExistingGuestCartDep,
    GuestCartDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.cart import (
    CartItemRequest,
    CartResponse,
    FavoritesResponse,
    RepeatOrderResponse,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    error_responses,
)

cart_router = APIRouter(
    tags=["cart"], route_class=DishkaRoute, responses=error_responses
)


@cart_router.get("/cart", response_model=CartResponse, summary="Получить корзину")
async def cart(
    user: OptionalUserDep,
    guest_cart_id: GuestCartDep,
    interactor: FromDishka[GetCartInteractor],
):
    return CartResponse.model_validate(
        await interactor(user, guest_cart_id), from_attributes=True
    )


@cart_router.put(
    "/cart/{pid}",
    response_model=CartResponse,
    summary="Установить количество товара в корзине",
)
async def change_cart(
    pid: Annotated[UUID, Path(description="UUID товара каталога.")],
    body: CartItemRequest,
    user: OptionalUserDep,
    guest_cart_id: GuestCartDep,
    interactor: FromDishka[SetCartItemInteractor],
):
    return CartResponse.model_validate(
        await interactor(
            CartItemDto(id=str(pid), quantity=body.quantity), user, guest_cart_id
        ),
        from_attributes=True,
    )


@cart_router.get(
    "/favorites", response_model=FavoritesResponse, summary="Получить избранные товары"
)
async def favorites(
    user: OptionalUserDep,
    guest_cart_id: GuestCartDep,
    interactor: FromDishka[GetFavoritesInteractor],
):
    return FavoritesResponse.model_validate(
        await interactor(user, guest_cart_id), from_attributes=True
    )


@cart_router.put(
    "/favorites/{pid}", response_model=FavoritesResponse, summary="Изменить избранное"
)
async def favorite(
    pid: Annotated[UUID, Path(description="UUID товара каталога.")],
    user: OptionalUserDep,
    guest_cart_id: GuestCartDep,
    interactor: FromDishka[SetFavoriteInteractor],
    add: Annotated[
        bool, Query(description="true добавляет товар в избранное, false удаляет.")
    ] = True,
):
    return FavoritesResponse.model_validate(
        await interactor(FavoriteDto(id=str(pid), add=add), user, guest_cart_id),
        from_attributes=True,
    )


@cart_router.post(
    "/orders/{oid}/repeat",
    response_model=RepeatOrderResponse,
    summary="Перенести товары заказа в корзину",
)
async def repeat(
    oid: Annotated[UUID, Path(description="UUID собственного заказа.")],
    user: CurrentUserDep,
    guest_cart_id: ExistingGuestCartDep,
    interactor: FromDishka[RepeatOrderInteractor],
):
    return RepeatOrderResponse.model_validate(
        await interactor(str(oid), user, guest_cart_id), from_attributes=True
    )
