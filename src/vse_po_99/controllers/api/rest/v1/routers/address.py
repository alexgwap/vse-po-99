from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Path

from vse_po_99.application.dto.address import SaveAddressDto
from vse_po_99.application.interactors.address import (
    DeleteAddressInteractor,
    ListAddressesInteractor,
    SaveAddressInteractor,
)
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.address import (
    AddressResponse,
    SaveAddressRequest,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    error_responses,
)

addresses_router = APIRouter(
    tags=["address"], route_class=DishkaRoute, responses=error_responses
)


@addresses_router.get(
    "/addresses",
    response_model=list[AddressResponse],
    summary="Список сохранённых адресов",
)
async def addresses(
    user: CurrentUserDep, interactor: FromDishka[ListAddressesInteractor]
):
    return [
        AddressResponse.model_validate(item, from_attributes=True)
        for item in await interactor(user)
    ]


@addresses_router.post(
    "/addresses", response_model=list[AddressResponse], summary="Добавить адрес"
)
@addresses_router.put(
    "/addresses/{aid}", response_model=list[AddressResponse], summary="Обновить адрес"
)
async def address(
    body: SaveAddressRequest,
    user: CurrentUserDep,
    interactor: FromDishka[SaveAddressInteractor],
    aid: UUID | None = None,
):
    return [
        AddressResponse.model_validate(item, from_attributes=True)
        for item in await interactor(
            SaveAddressDto(id=str(aid) if aid else None, **body.model_dump()), user
        )
    ]


@addresses_router.delete(
    "/addresses/{aid}", response_model=list[AddressResponse], summary="Удалить адрес"
)
async def remove_address(
    aid: Annotated[
        UUID, Path(description="UUID сохранённого адреса текущего пользователя.")
    ],
    user: CurrentUserDep,
    interactor: FromDishka[DeleteAddressInteractor],
):
    return [
        AddressResponse.model_validate(item, from_attributes=True)
        for item in await interactor(str(aid), user)
    ]
