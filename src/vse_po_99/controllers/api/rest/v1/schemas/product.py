from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from vse_po_99.application.dto.product import ProductSearchDto
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    Money,
    NonnegativeMoney,
    PositiveMeasurement,
    ProductQuantityRequest,
    Quantity,
    RequestModel,
)
from vse_po_99.domain.product import ProductComponent, ProductKind


class ProductRequest(RequestModel):
    """
    Создание черновика или полное обновление товара каталога. Для публикации нужно
    загруженное фото.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Ролл с лососем",
                    "slug": "salmon-roll",
                    "price": "199.50",
                    "weight_g": 240,
                    "pieces": 8,
                },
                {
                    "name": "Сет Классический",
                    "slug": "set-classic",
                    "kind": "BUNDLE",
                    "price": "350.25",
                    "parts": [
                        {"id": "0190aabb-1234-7000-8000-0123456789ab", "quantity": 2}
                    ],
                },
            ]
        }
    )

    name: str = Field(
        description="Название позиции меню.", examples=["Сет Классический"]
    )
    slug: str = Field(
        pattern="^[a-z0-9-]+$",
        max_length=120,
        description=(
            "Публичный идентификатор для ссылки на товар. Допустимы строчные "
            "латинские буквы, цифры и дефис."
        ),
        examples=["set-classic"],
    )
    kind: ProductKind = Field(
        ProductKind.SIMPLE,
        description="Обычный товар SIMPLE или набор BUNDLE.",
        examples=["BUNDLE"],
    )
    price: Money = Field(
        description=(
            "Фактическая цена в рублях. Для набора указывается цена всего набора."
        ),
        examples=["350.25"],
    )
    description: str | None = Field(None, description="Описание для карточки товара.")
    ingredients: str | None = Field(
        None,
        description="Состав в виде текста для витрины и поиска.",
        examples=["Рис, лосось, нори"],
    )
    old_price: Money | None = Field(
        None,
        description="Прежняя цена в рублях. Указывается для отображения скидки.",
        examples=["390.00"],
    )
    weight_g: PositiveMeasurement | None = Field(
        None, description="Вес порции в граммах.", examples=[320]
    )
    pieces: Quantity | None = Field(
        None, description="Число штук в одной порции.", examples=[8]
    )
    kcal_per_100g: PositiveMeasurement | None = Field(
        None,
        description="Энергетическая ценность на 100 граммов, в килокалориях.",
        examples=[210],
    )
    new: bool = Field(False, description="Отметка новинки.")
    spicy: bool = Field(False, description="Отметка острого блюда.")
    standalone: bool = Field(
        True, description="Товар можно показывать и продавать как отдельную позицию."
    )
    published: bool = Field(
        False,
        description=(
            "Показывать на витрине. Публикация требует фото, а для набора также "
            "непустого состава."
        ),
    )
    archived: bool = Field(
        False, description="Скрыть позицию из публичного каталога через архивирование."
    )
    parts: list[ProductQuantityRequest] = Field(
        default_factory=list,
        max_length=100,
        description=(
            "Состав набора в порядке показа. Каждый компонент указывается один раз с "
            "количеством порций."
        ),
    )

    def product_fields(self) -> dict:
        return self.model_dump(exclude={"parts"}) | {
            "parts": tuple(
                ProductComponent(id=str(part.id), quantity=part.quantity)
                for part in self.parts
            )
        }


class ProductSearchRequest(RequestModel):
    """
    Фильтры и пагинация каталога. Между разделами действует ИЛИ, между остальными
    фильтрами действует И.
    """

    q: str | None = Field(
        None,
        description="Подстрока для поиска по названию, описанию или ингредиентам.",
        examples=["лосось"],
    )
    minimum: NonnegativeMoney | None = Field(
        None,
        description="Нижняя граница цены в рублях, включительно.",
        examples=["99.50"],
    )
    maximum: NonnegativeMoney | None = Field(
        None,
        description="Верхняя граница цены в рублях, включительно.",
        examples=["700.00"],
    )
    available: bool | None = Field(
        None,
        description=(
            "true выбирает доступные к покупке позиции, false выбирает позиции из "
            "стоп-листа."
        ),
    )
    new: bool | None = Field(None, description="Фильтр по отметке новинки.")
    spicy: bool | None = Field(None, description="Фильтр по остроте.")
    discount: bool | None = Field(None, description="Фильтр по наличию скидки.")
    sections: list[UUID] = Field(
        default_factory=list,
        description=(
            "UUID разделов. Передавайте параметр несколько раз для выбора нескольких "
            "разделов."
        ),
    )
    sort: Literal[
        "popular",
        "manual",
        "price",
        "price_desc",
        "fresh",
        "discount",
        "weight",
        "created",
        "updated",
    ] = Field(
        "price",
        description=(
            "Порядок выдачи. price и price_desc сортируют по цене, fresh по свежести "
            "публикации, created и updated по датам записи, discount по величине "
            "скидки, weight по весу, manual по позиции в разделе, popular по продажам "
            "за 30 суток."
        ),
    )
    offset: int = Field(
        0, ge=0, description="Число пропущенных позиций отсортированной выборки."
    )
    limit: int = Field(
        24, ge=1, le=100, description="Максимальное число карточек на странице."
    )

    def to_dto(self) -> ProductSearchDto:
        return ProductSearchDto(
            **self.model_dump(exclude={"sections"}),
            sections=tuple(map(str, self.sections)),
        )

    @model_validator(mode="after")
    def prices(self):
        if self.minimum and self.maximum is not None and self.maximum < self.minimum:
            raise ValueError("invalid_price_range")
        return self


class PortionResponse(BaseModel):
    """Компонент набора или снимок порции в заказе."""

    id: UUID = Field(description="UUID товара-компонента.")
    name: str = Field(description="Название компонента.", examples=["Ролл с лососем"])
    quantity: int = Field(
        description="Количество порций компонента в данном контексте.", examples=[2]
    )


class ProductCardResponse(BaseModel):
    """Публичные поля товара для каталога и корзины."""

    id: UUID = Field(description="Внутренний UUID товара.")
    name: str = Field(
        description="Название позиции меню.", examples=["Сет Классический"]
    )
    slug: str | None = Field(
        description="Публичный идентификатор позиции для ссылки.",
        examples=["set-classic"],
    )
    kind: ProductKind = Field(
        description="Категория состава товара, SIMPLE или BUNDLE.", examples=["BUNDLE"]
    )
    price: Decimal = Field(
        description="Действующая цена в рублях.", examples=["350.25"]
    )
    old_price: Decimal | None = Field(
        description="Прежняя цена в рублях, если задана.", examples=["390.00"]
    )
    ingredients: str | None = Field(description="Текстовый состав блюда.")
    photo: str | None = Field(
        description="Публичный URL фотографии или null, если фото ещё нет."
    )
    is_active: bool = Field(
        description="Доступность для покупки. false означает стоп-лист."
    )
    weight_g: int | None = Field(description="Вес порции в граммах.", examples=[320])
    kcal_per_100g: int | None = Field(
        description="Килокалории на 100 граммов.", examples=[210]
    )
    pieces: int | None = Field(description="Число штук на одну порцию.", examples=[8])
    spicy: bool = Field(description="Признак острого блюда.")
    new: bool = Field(description="Отметка новинки.")


class ProductResponse(ProductCardResponse):
    """Детальная карточка товара на витрине."""

    description: str | None = Field(description="Полное описание товара.")
    parts: list[PortionResponse] = Field(
        description=(
            "Компоненты набора в порядке показа. Для обычного товара список пуст."
        )
    )


class CatalogPageResponse(BaseModel):
    """Страница публичного каталога."""

    items: list[ProductCardResponse] = Field(description="Карточки выбранной страницы.")
    total: int = Field(
        description="Число товаров после применения фильтров до пагинации."
    )
    next: int | None = Field(
        description="Смещение следующей страницы или null, если она отсутствует.",
        examples=[24],
    )


class StaffProductCardResponse(ProductCardResponse):
    """Рабочая карточка товара с состоянием публикации."""

    description: str | None = Field(description="Полное описание товара.")
    standalone: bool = Field(description="Разрешена самостоятельная продажа товара.")
    archived: bool = Field(description="Товар отправлен в архив.")
    published_at: datetime | None = Field(
        description="Время публикации. null у товара, который не опубликован."
    )
    created_at: datetime = Field(description="Время создания записи.")
    updated_at: datetime = Field(description="Время последнего изменения записи.")


class StaffProductResponse(StaffProductCardResponse):
    """Детальная карточка для сотрудников, в том числе для черновиков."""

    parts: list[PortionResponse] = Field(
        description="Текущий состав набора в порядке показа."
    )


class StaffPageResponse(BaseModel):
    """Страница рабочего каталога."""

    total: int = Field(
        description="Число записей после применения фильтров до пагинации."
    )
    next: int | None = Field(
        description="Смещение следующей страницы или null, если она отсутствует.",
        examples=[24],
    )
    items: list[StaffProductCardResponse] = Field(
        description="Рабочие карточки выбранной страницы."
    )


class BundleRefResponse(BaseModel):
    """Набор, в состав которого входит товар."""

    id: UUID = Field(description="UUID набора.")
    name: str = Field(description="Название набора.")


class AvailabilityResponse(BaseModel):
    """Результат изменения стоп-листа."""

    available: bool = Field(description="Новое состояние доступности товара.")
    bundles: list[BundleRefResponse] = Field(
        description=(
            "Связанные наборы для сведения сотрудника. Их доступность не меняется "
            "автоматически."
        )
    )


class PhotoResponse(BaseModel):
    """
    Идентификатор принятой фоновой загрузки. Успех PUT проверяется по появлению нового
    URL в карточке.
    """

    key: str = Field(
        description="Ключ будущего объекта в хранилище.",
        examples=["menu/0190aabb-1234-7000-8000-0123456789ab.webp"],
    )
