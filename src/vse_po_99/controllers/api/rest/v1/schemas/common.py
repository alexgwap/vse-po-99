from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
)


class RequestModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_min_length=1, str_max_length=2000
    )


Quantity = Annotated[int, Field(gt=0, le=999)]


Money = Annotated[Decimal, Field(gt=0, le=1_000_000, decimal_places=2)]
NonnegativeMoney = Annotated[Decimal, Field(ge=0, max_digits=21, decimal_places=2)]
PositiveMeasurement = Annotated[int, Field(gt=0, le=1_000_000)]


Phone = Annotated[
    str,
    Field(
        pattern=r"^(?:\+7|7|8)[0-9]{10}$",
        description=(
            "Российский номер: +7, 7 или 8 и десять цифр без разделителей. "
            "При записи приводится к формату +7."
        ),
        examples=["+79001234567", "89001234567"],
    ),
    AfterValidator(lambda phone: "+7" + phone[-10:]),
]


class ProductQuantityRequest(RequestModel):
    """Ссылка на товар и количество в рецепте или заказе."""

    id: UUID = Field(description="UUID товара каталога.")
    quantity: Quantity = Field(
        description="Число единиц товара или порций компонента.", examples=[2]
    )


class FailureResponse(BaseModel):
    """Ошибка запроса или бизнес-операции."""

    detail: str = Field(
        description=(
            "Код ошибки либо сообщение HTTP. Обрабатывайте вместе со статусом ответа."
        ),
        examples=["stale_version"],
    )


class InvalidFieldResponse(BaseModel):
    """Ошибка проверки отдельного поля запроса."""

    loc: list[str | int] = Field(
        description="Путь к полю. Числа обозначают индексы элементов массива.",
        examples=[["body", "items", 0, "quantity"]],
    )
    type: str = Field(
        description="Машиночитаемый тип ошибки валидации.", examples=["greater_than"]
    )


class InvalidInputResponse(BaseModel):
    """Ошибка входных данных."""

    detail: str | list[InvalidFieldResponse] = Field(
        description=(
            "Машиночитаемый код бизнес-правила или список ошибок отдельных полей."
        )
    )


error_responses: dict[int | str, dict[str, Any]] = {
    401: {"model": FailureResponse, "description": "Требуется действующая сессия"},
    403: {"model": FailureResponse, "description": "Недостаточно прав"},
    404: {"model": FailureResponse, "description": "Ресурс не найден или недоступен"},
    409: {"model": FailureResponse, "description": "Конфликт с текущим состоянием"},
    422: {"model": InvalidInputResponse, "description": "Проверка запроса не пройдена"},
    503: {"model": FailureResponse, "description": "Операция временно недоступна"},
}

rate_limit_response: dict[int | str, dict[str, Any]] = {
    429: {
        "model": FailureResponse,
        "description": "Превышен лимит запросов",
        "headers": {
            "Retry-After": {
                "description": "Через сколько секунд можно повторить запрос.",
                "schema": {"type": "integer"},
            },
        },
    }
}
