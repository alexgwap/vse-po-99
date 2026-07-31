from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, HTTPException, status

from fastapi_email_password.application.dto.product import (
    ProductCreateDto,
    ProductUpdateDto,
)
from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.interactors.product import (
    CreateProductInteractor,
    DeleteProductInteractor,
    GetProductInteractor,
    ListProductsInteractor,
    UpdateProductInteractor,
)
from fastapi_email_password.application.interfaces import PublicUrlBuilder
from fastapi_email_password.controllers.api.rest.v1.dependencies.auth import get_user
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
    body: ProductCreateRequest,
    interactor: FromDishka[CreateProductInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
    user: Annotated[SessionDto, Depends(get_user)],
) -> ProductResponse:
    product = await interactor(ProductCreateDto(**body.model_dump()), user.user_id)
    return ProductResponse.from_domain(product, url_builder)


@products_router.get("", response_model=list[ProductResponse])
async def list_products(
    interactor: FromDishka[ListProductsInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
    limit: int = 10,
    offset: int = 0,
) -> list[ProductResponse]:
    products = await interactor(limit, offset)
    return [ProductResponse.from_domain(p, url_builder) for p in products]


@products_router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    interactor: FromDishka[GetProductInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
) -> ProductResponse:
    product = await interactor(product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return ProductResponse.from_domain(product, url_builder)


@products_router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    body: ProductUpdateRequest,
    interactor: FromDishka[UpdateProductInteractor],
    url_builder: FromDishka[PublicUrlBuilder],
    user: Annotated[SessionDto, Depends(get_user)],
) -> ProductResponse:
    dto = ProductUpdateDto(**body.model_dump(exclude_unset=True))
    product = await interactor(product_id, dto, user.user_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return ProductResponse.from_domain(product, url_builder)


@products_router.delete(
    "/{product_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_product(
    product_id: str,
    interactor: FromDishka[DeleteProductInteractor],
    user: Annotated[SessionDto, Depends(get_user)],
) -> None:
    await interactor(product_id, user.user_id)
