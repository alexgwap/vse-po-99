from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
)

from vse_po_99.application.dto.restaurant import (
    SaveContentDto,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    Money,
    NonnegativeMoney,
    RequestModel,
)
from vse_po_99.domain.restaurant import PaymentMethod

Clock = Annotated[str, Field(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")]


Hours = tuple[Clock, Clock] | None


class RestaurantSettingsRequest(RequestModel):
    """Полная конфигурация ресторана. Влияет на оформление новых заказов."""

    model_config = ConfigDict(
        str_min_length=0,
        json_schema_extra={
            "examples": [
                {
                    "name": "Всё по 99",
                    "phone": "+7 (3452) 57-99-15",
                    "address": "Тюмень, Пермякова, 7Б, ТЦ «Матрикс», 3 этаж",
                    "contacts": {"email": "shop@example.org"},
                    "hours": [
                        ["10:00", "23:00" if day in (4, 5) else "22:00"]
                        for day in range(7)
                    ],
                    "exceptions": {},
                    "tariffs": {"8": "200.00", "10": "250.00"},
                    "minimum": "700.00",
                    "pickup_minimum": "0.00",
                    "payments": ["cash", "terminal", "transfer"],
                    "horizon": 7,
                    "closed": False,
                    "delivery": True,
                    "pickup": True,
                    "preorder_only": False,
                    "announcement": "",
                    "policy": "Пример текста политики для проверки запроса.",
                },
            ]
        },
    )
    name: str = Field(
        min_length=1,
        description="Отображаемое название ресторана.",
        examples=["Всё по 99"],
    )
    phone: str = Field(
        min_length=5,
        description="Публичный телефон в формате для отображения.",
        examples=["+7 (3452) 57-99-15"],
    )
    address: str = Field(
        min_length=3,
        description="Адрес ресторана и точки самовывоза.",
        examples=["Тюмень, Пермякова, 7Б, ТЦ «Матрикс», 3 этаж"],
    )
    contacts: dict[str, str] = Field(
        description="Справочник дополнительных контактов или ссылок.",
        examples=[{"email": "shop@example.org"}],
    )
    hours: list[Hours] = Field(
        description=(
            "График с понедельника по воскресенье. Каждый элемент содержит время "
            "открытия и закрытия в Тюмени либо null для выходного."
        ),
        examples=[
            [
                ["10:00", "22:00"],
                ["10:00", "22:00"],
                ["10:00", "22:00"],
                ["10:00", "22:00"],
                ["10:00", "23:00"],
                ["10:00", "23:00"],
                ["10:00", "22:00"],
            ]
        ],
    )
    exceptions: dict[date, Hours] = Field(
        description=(
            "График на конкретные даты. Значение null закрывает день, пара времени "
            "заменяет стандартный график."
        ),
        examples=[{"2030-01-01": None}],
    )
    tariffs: dict[Annotated[str, Field(pattern="^[1-9][0-9]*$")], Money] = Field(
        description=(
            "Ключи фиксированных тарифов доставки и их стоимость в рублях. Например, "
            "ключ 8 обозначает зону до 8 км."
        ),
        examples=[{"8": "200.00", "10": "250.00"}],
    )
    minimum: NonnegativeMoney = Field(
        description=(
            "Минимальная стоимость товаров для доставки, без платы за доставку, в "
            "рублях."
        ),
        examples=["700.00"],
    )
    pickup_minimum: NonnegativeMoney = Field(
        description="Минимальная стоимость товаров для самовывоза в рублях.",
        examples=["0.00"],
    )
    payments: list[PaymentMethod] = Field(
        min_length=1,
        description="Разрешённые способы оплаты при получении.",
        examples=[["cash", "terminal", "transfer"]],
    )
    horizon: int = Field(
        ge=1,
        le=90,
        description="На сколько календарных дней вперёд разрешён предзаказ.",
        examples=[7],
    )
    closed: bool = Field(
        description=(
            "Приостановить приём всех новых заявок. Имеет приоритет над отдельными "
            "способами получения."
        )
    )
    delivery: bool = Field(description="Разрешить приём новых заявок на доставку.")
    pickup: bool = Field(description="Разрешить приём новых заявок на самовывоз.")
    preorder_only: bool = Field(
        description="Принимать заявки только с запланированным временем получения."
    )
    announcement: str = Field(description="Публичное объявление о работе ресторана.")
    policy: str = Field(
        max_length=50000, description="Текст политики обработки персональных данных."
    )


class ContentRequest(RequestModel):
    """Редактируемый контент витрины. Публикацией управляют enabled и окно показа."""

    kind: Literal[
        "category", "collection", "banner", "page", "promotion", "announcement"
    ] = Field(description="Вид блока или страницы.", examples=["banner"])
    title: str = Field(description="Заголовок для витрины.", examples=["Летнее меню"])
    slug: str = Field(
        pattern="^[a-z0-9-]+$",
        description="Идентификатор блока или страницы для публичного адреса.",
        examples=["summer-menu"],
    )
    body: str | None = Field(
        None, max_length=50000, description="Текст контента, если он предусмотрен."
    )
    target: str | None = Field(
        None,
        pattern="^/(products|sections|pages)/[a-zA-Z0-9-]+$",
        description=(
            "Относительный путь на клиентской витрине. Используйте slug товара, "
            "раздела или страницы."
        ),
        examples=["/products/set-classic"],
    )
    position: int = Field(
        0,
        description="Позиция в порядке показа: меньшие значения идут раньше.",
        examples=[10],
    )
    upsell: bool = Field(False, description="Использовать товары блока как допродажи.")
    enabled: bool = Field(
        True, description="Разрешить публикацию блока в его окне показа."
    )
    starts: AwareDatetime | None = Field(
        None,
        description="Начало показа с UTC-смещением. null оставляет начало открытым.",
    )
    ends: AwareDatetime | None = Field(
        None,
        description="Окончание показа с UTC-смещением. null оставляет конец открытым.",
    )
    products: list[UUID] = Field(
        default_factory=list, description="UUID товаров блока в порядке размещения."
    )

    def to_dto(self, content_id: UUID | None = None) -> SaveContentDto:
        return SaveContentDto(
            id=str(content_id) if content_id else None,
            products=[str(pid) for pid in self.products],
            **self.model_dump(exclude={"products"}),
        )


class ContentResponse(ContentRequest):
    """Сохранённый блок витрины с медиа и датами изменения."""

    id: UUID = Field(description="UUID содержимого для административных операций.")
    photo: str | None = Field(
        description="Публичный URL изображения блока, если оно загружено."
    )
    created_at: AwareDatetime = Field(description="Момент создания блока.")
    updated_at: AwareDatetime = Field(
        description="Момент последнего сохранённого изменения."
    )


class HomeResponse(BaseModel):
    """Данные главной страницы витрины или административного представления контента."""

    conditions: RestaurantSettingsRequest = Field(
        description="Текущие условия ресторана."
    )
    callback: AwareDatetime | None = Field(
        description=(
            "Время ближайшего открытия для обратного звонка, когда ресторан закрыт."
        )
    )
    content: list[ContentResponse] = Field(
        description="Блоки, доступные в выбранном представлении главной страницы."
    )
