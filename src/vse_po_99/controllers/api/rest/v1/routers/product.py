from typing import Annotated, Literal
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, File, Path, Query, UploadFile

from vse_po_99.application.dto.product import (
    ProductAvailabilityDto,
    ProductCreateDto,
    ProductUpdateDto,
    ReplacePhotoDto,
)
from vse_po_99.application.interactors.product import (
    CreateProductInteractor,
    GetProductInteractor,
    ListProductsInteractor,
    ReplacePhotoInteractor,
    SetProductAvailabilityInteractor,
    UpdateProductInteractor,
)
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    FailureResponse,
    error_responses,
)
from vse_po_99.controllers.api.rest.v1.schemas.product import (
    AvailabilityResponse,
    CatalogPageResponse,
    PhotoResponse,
    ProductRequest,
    ProductResponse,
    ProductSearchRequest,
    StaffPageResponse,
    StaffProductCardResponse,
    StaffProductResponse,
)
from vse_po_99.domain.errors import RuleCode, require

products_router = APIRouter(
    tags=["product"], route_class=DishkaRoute, responses=error_responses
)
staff_products_router = APIRouter(
    tags=["product"], route_class=DishkaRoute, responses=error_responses
)
admin_products_router = APIRouter(
    tags=["product"], route_class=DishkaRoute, responses=error_responses
)


@admin_products_router.post(
    "/products", response_model=StaffProductCardResponse, summary="Создать товар"
)
async def create_product(
    body: ProductRequest,
    user: CurrentUserDep,
    interactor: FromDishka[CreateProductInteractor],
):
    return StaffProductCardResponse.model_validate(
        await interactor(ProductCreateDto(**body.product_fields()), user),
        from_attributes=True,
    )


@admin_products_router.put(
    "/products/{pid}",
    response_model=StaffProductCardResponse,
    summary="Обновить товар",
)
async def edit_product(
    pid: Annotated[UUID, Path(description="UUID товара каталога.")],
    body: ProductRequest,
    user: CurrentUserDep,
    interactor: FromDishka[UpdateProductInteractor],
):
    return StaffProductCardResponse.model_validate(
        await interactor(ProductUpdateDto(id=str(pid), **body.product_fields()), user),
        from_attributes=True,
    )


@products_router.get(
    "/products",
    response_model=CatalogPageResponse,
    summary="Получить публичный каталог",
)
async def catalog(
    filters: Annotated[ProductSearchRequest, Query()],
    interactor: FromDishka[ListProductsInteractor],
):
    return CatalogPageResponse.model_validate(
        await interactor(filters.to_dto()), from_attributes=True
    )


@products_router.get(
    "/products/{pid}",
    response_model=ProductResponse,
    summary="Получить публичную карточку товара",
)
async def product(
    pid: Annotated[
        str,
        Path(
            min_length=1,
            max_length=120,
            pattern=r"^[a-zA-Z0-9-]+$",
            description="Публичный slug товара или UUID.",
        ),
    ],
    interactor: FromDishka[GetProductInteractor],
):
    return ProductResponse.model_validate(await interactor(pid), from_attributes=True)


@staff_products_router.get(
    "/products",
    response_model=StaffPageResponse,
    summary="Получить рабочий каталог",
)
async def full_menu(
    filters: Annotated[ProductSearchRequest, Query()],
    user: CurrentUserDep,
    interactor: FromDishka[ListProductsInteractor],
):
    return StaffPageResponse.model_validate(
        await interactor(
            filters.to_dto(),
            user,
        ),
        from_attributes=True,
    )


@staff_products_router.get(
    "/products/{pid}",
    response_model=StaffProductResponse,
    summary="Получить рабочую карточку товара",
)
async def staff_product(
    pid: Annotated[UUID, Path(description="UUID товара каталога.")],
    user: CurrentUserDep,
    interactor: FromDishka[GetProductInteractor],
):
    return StaffProductResponse.model_validate(
        await interactor(str(pid), user), from_attributes=True
    )


@staff_products_router.put(
    "/products/{pid}/availability",
    response_model=AvailabilityResponse,
    summary="Изменить доступность товара",
)
async def availability(
    pid: Annotated[UUID, Path(description="UUID товара каталога.")],
    available: Annotated[
        bool,
        Query(description="true возвращает товар в продажу, false ставит в стоп-лист."),
    ],
    user: CurrentUserDep,
    interactor: FromDishka[SetProductAvailabilityInteractor],
):
    return AvailabilityResponse.model_validate(
        await interactor(
            ProductAvailabilityDto(id=str(pid), available=available), user
        ),
        from_attributes=True,
    )


@admin_products_router.put(
    "/{resource}/{pid}/photo",
    response_model=PhotoResponse,
    status_code=202,
    summary="Загрузить фотографию товара или контента",
    responses={
        413: {"model": FailureResponse, "description": "Недопустимый размер файла"}
    },
)
async def replace_photo(
    resource: Annotated[
        Literal["products", "content"],
        Path(description="Тип объекта, к которому относится фотография."),
    ],
    pid: Annotated[
        UUID, Path(description="UUID товара или блока для указанного ресурса.")
    ],
    file: Annotated[
        UploadFile,
        File(
            description=(
                "Изображение JPEG, PNG или WebP. После ответа 202 файл будет "
                "обработан в фоне. По умолчанию максимальный размер файла 5 МиБ."
            )
        ),
    ],
    user: CurrentUserDep,
    interactor: FromDishka[ReplacePhotoInteractor],
    settings: FromDishka[Settings],
):
    user.require_admin()
    maximum = settings.s3.max_upload_bytes
    data = await file.read(maximum + 1)
    require(0 < len(data) <= maximum, RuleCode.PHOTO_SIZE)
    return PhotoResponse.model_validate(
        await interactor(
            ReplacePhotoDto(
                id=str(pid),
                kind="product" if resource == "products" else "content",
                data=data,
            ),
            user,
        ),
        from_attributes=True,
    )
