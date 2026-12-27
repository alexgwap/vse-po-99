from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
)

from vse_po_99.controllers.api.rest.v1.schemas.common import RequestModel
from vse_po_99.controllers.api.rest.v1.schemas.product import (
    ProductCardResponse,
)
from vse_po_99.domain.cart import MAX_CART_QUANTITY


class CartItemRequest(RequestModel):
    """Установка конечного количества позиции корзины."""

    quantity: int = Field(
        ge=0,
        le=MAX_CART_QUANTITY,
        description="Количество после операции. Ноль удаляет позицию.",
        examples=[2],
    )


class LostItemResponse(BaseModel):
    """Позиция, карточка которой больше недоступна."""

    id: UUID = Field(description="UUID отсутствующего товара.")
    is_active: Literal[False] = Field(
        description="Для недоступной карточки всегда false."
    )
    quantity: int = Field(description="Сохранённое количество позиции.")
    subtotal: None = Field(
        description="Стоимость недоступной позиции не рассчитывается."
    )


class CartItemResponse(ProductCardResponse):
    """Карточка товара с количеством и стоимостью строки."""

    quantity: int = Field(description="Количество единиц в позиции.", examples=[2])
    subtotal: Decimal | None = Field(
        description="Стоимость строки в рублях. null, если товар нельзя купить.",
        examples=["700.50"],
    )


class FavoritesResponse(BaseModel):
    """Список избранных позиций. Может включать недоступные карточки."""

    items: list[CartItemResponse | LostItemResponse] = Field(
        description="Товары или сокращённые записи недоступных позиций."
    )


class CartResponse(FavoritesResponse):
    """Актуальная корзина после чтения или изменения позиции."""

    upsell: list[ProductCardResponse] = Field(
        description="Доступные допродажи. Клиент добавляет их отдельной командой."
    )
    total: Decimal = Field(
        description="Сумма доступных позиций в рублях без доставки.",
        examples=["700.50"],
    )


class DifferenceResponse(BaseModel):
    """Сравнение цены в истории заказа с текущей ценой позиции."""

    id: UUID = Field(description="UUID товара из предыдущего заказа.")
    was: Decimal = Field(
        description="Цена единицы в предыдущем заказе, в рублях.", examples=["350.25"]
    )
    now: Decimal | None = Field(
        description="Текущая цена единицы в рублях. null, если позиция недоступна.",
        examples=["360.00"],
    )


class RepeatOrderResponse(BaseModel):
    """Результат переноса позиций заказа в корзину."""

    cart: CartResponse = Field(description="Корзина после переноса доступных позиций.")
    changes: list[DifferenceResponse] = Field(
        description="Позиции с изменившейся ценой или доступностью."
    )
