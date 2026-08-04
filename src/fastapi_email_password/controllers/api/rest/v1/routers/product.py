from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, HTTPException, Response, status

from fastapi_email_password.application.dto.product import (
    ProductCreateDto,
    ProductUpdateDto,
)
from fastapi_email_password.application.interactors.product import (
    CreateProductInteractor,
    DeleteProductInteractor,
    GetProductInteractor,
    ListProductsInteractor,
    UpdateProductInteractor,
)
from fastapi_email_password.application.interfaces import PublicUrlBuilder
from fastapi_email_password.controllers.api.rest.v1.dependencies.auth import (
    UserSessionDep,
)
from fastapi_email_password.controllers.api.rest.v1.dependencies.pagination import (
    PaginationDep,
)
from fastapi_email_password.controllers.api.rest.v1.schemas.product import (
    ProductCreateRequest,
    ProductResponse,
    ProductUpdateRequest,
)

products_router = APIRouter(
    prefix="/products",
    tags=["products"],
    route_class=DishkaRoute,
)


@products_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=ProductResponse,
)
async def create_product(
    creation: ProductCreateRequest,
    user: UserSessionDep,
    response: Response,
    interactor: FromDishka[CreateProductInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> ProductResponse:
    product = await interactor(ProductCreateDto(**creation.model_dump()), user.user_id)
    response.headers["Location"] = f"/products/{product.id}"
    return ProductResponse.from_domain(product, url_builder)


@products_router.get(
    "", status_code=status.HTTP_200_OK, response_model=list[ProductResponse]
)
async def list_products(
    pagination: PaginationDep,
    interactor: FromDishka[ListProductsInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> list[ProductResponse]:
    products = await interactor(pagination.limit, pagination.offset)
    return [ProductResponse.from_domain(p, url_builder) for p in products]


@products_router.get(
    "/{product_id}", status_code=status.HTTP_200_OK, response_model=ProductResponse
)
async def get_product(
    product_id: str,
    interactor: FromDishka[GetProductInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> ProductResponse:
    product = await interactor(product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return ProductResponse.from_domain(product, url_builder)


@products_router.patch(
    "/{product_id}", status_code=status.HTTP_200_OK, response_model=ProductResponse
)
async def update_product(
    product_id: str,
    update: ProductUpdateRequest,
    user: UserSessionDep,
    interactor: FromDishka[UpdateProductInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> ProductResponse:
    dto = ProductUpdateDto(**update.model_dump(exclude_unset=True))
    product = await interactor(product_id, dto, user.user_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return ProductResponse.from_domain(product, url_builder)


@products_router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: str,
    user: UserSessionDep,
    interactor: FromDishka[DeleteProductInteractor],
) -> None:
    await interactor(product_id, user.user_id)
