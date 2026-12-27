from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
)

from vse_po_99.controllers.api.rest.v1.schemas.common import (
    Phone,
    RequestModel,
)
from vse_po_99.controllers.api.rest.v1.schemas.order import (
    DeliveryResponse,
    KitchenResponse,
    OperatorResponse,
    OrderSummaryResponse,
)
from vse_po_99.domain.order import (
    FulfillmentMethod,
    OrderStatus,
)
from vse_po_99.domain.restaurant import PaymentMethod


class ReportPeriodRequest(RequestModel):
    """Календарные границы периода в часовом поясе Тюмени."""

    start: date | None = Field(
        None,
        description="Первый календарный день периода, включительно.",
        examples=["2030-07-01"],
    )
    end: date | None = Field(
        None,
        description=(
            "Последний календарный день периода, включительно. В ответе конец "
            "представлен как полночь следующего дня."
        ),
        examples=["2030-07-12"],
    )


class OrderQueueRequest(ReportPeriodRequest):
    """Фильтры рабочей очереди. Набор групп зависит от выбранного экрана."""

    group: (
        Literal[
            "new",
            "claimed",
            "missed",
            "preorders",
            "pickup",
            "waiting",
            "mine",
            "active",
            "history",
            "today",
        ]
        | None
    ) = Field(
        None, description="Группа заказов внутри рабочего экрана.", examples=["new"]
    )
    status: OrderStatus | None = Field(
        None, description="Фильтр по статусу заказа.", examples=["pending"]
    )
    number: int | None = Field(
        None, gt=0, description="Поиск по короткому номеру заказа.", examples=[123]
    )
    phone: Phone | None = Field(None, description="Поиск по телефону покупателя.")
    source: Literal["phone", "site"] | None = Field(
        None,
        description=(
            "Источник заказа. site для корзины сайта, phone для заявки, введённой "
            "сотрудником."
        ),
        examples=["site"],
    )
    actual: PaymentMethod | None = Field(
        None,
        description="Фильтр по фактически принятому способу оплаты.",
        examples=["terminal"],
    )
    method: FulfillmentMethod | None = Field(
        None, description="Фильтр по способу получения.", examples=["delivery"]
    )
    sort: Literal["recent", "updated", "due", "oldest", "number"] | None = Field(
        None,
        description=(
            "Сортировка по давности создания, обновлению, сроку получения или номеру."
        ),
        examples=["updated"],
    )
    date_by: Literal["created", "updated_at", "completed", "cancelled"] = Field(
        "created",
        description=(
            "Какое поле события используется для фильтра по календарному периоду."
        ),
        examples=["created"],
    )
    offset: int = Field(
        0, ge=0, description="Число пропущенных заказов отсортированной выборки."
    )
    limit: int = Field(
        24, ge=1, le=100, description="Максимальное число заказов на странице."
    )


class QueueResponse(BaseModel):
    """Рабочая очередь с карточками выбранного экрана."""

    items: list[OperatorResponse | DeliveryResponse | KitchenResponse] = Field(
        description="Карточки оператора, кухни или доставки в зависимости от screen."
    )
    counts: dict[str, int] = Field(description="Число заказов по группам очередей.")
    total: int = Field(
        description=(
            "Число заказов, подходящих под фильтры, до постраничного ограничения."
        )
    )
    expected_cash: Decimal | None = Field(
        None,
        description=(
            "Ожидаемые наличные по активным доставкам текущего сотрудника, в рублях. "
            "На других экранах null."
        ),
        examples=["900.50"],
    )
    received_cash: Decimal | None = Field(
        None,
        description=(
            "Фактически принятые наличные за период по доставкам текущего "
            "сотрудника, в рублях. На других экранах null."
        ),
        examples=["0.00"],
    )


class RevenueGroupResponse(BaseModel):
    """Число завершений и выручка по одному значению группировки."""

    group: str | datetime | None = Field(
        description=(
            "Значение группировки, например канал, метод оплаты, сотрудник или начало "
            "временного интервала."
        ),
        examples=["site"],
    )
    orders: int = Field(
        description="Количество завершённых заказов в группе.", examples=[2]
    )
    revenue: Decimal = Field(
        description="Выручка группы в рублях с доставкой.", examples=["1000.00"]
    )


class ProductRevenueResponse(BaseModel):
    """Продажи отдельной позиции меню, включая наборы как самостоятельные позиции."""

    product: UUID = Field(description="UUID проданного товара.")
    name: str = Field(description="Название из снимков проданных позиций.")
    units: int = Field(description="Число проданных единиц или наборов.", examples=[2])
    revenue: Decimal = Field(
        description="Выручка от позиции в рублях без доставки.", examples=["700.50"]
    )


class CourierCashResponse(BaseModel):
    """Фактические наличные по назначенному курьеру."""

    courier: UUID = Field(description="UUID курьера, закреплённого за заказами.")
    cash: Decimal = Field(
        description="Сумма заказов, фактически оплаченных наличными, в рублях.",
        examples=["900.50"],
    )


class StaffPaymentResponse(BaseModel):
    """Оплата по сотруднику, который зафиксировал выдачу или завершение доставки."""

    author: UUID = Field(description="UUID сотрудника, зафиксировавшего оплату.")
    author_role: str | None = Field(
        description="Роль сотрудника на дату события, если сохранена.",
        examples=["COURIER"],
    )
    actual: PaymentMethod = Field(
        description="Фактический способ оплаты заказов группы.", examples=["terminal"]
    )
    orders: int = Field(description="Число оплат в группе.", examples=[1])
    revenue: Decimal = Field(
        description="Сумма оплат по группе, в рублях.", examples=["900.50"]
    )


class SalesReportResponse(BaseModel):
    """
    Отчёт по завершённым заказам за период с отдельными метриками текущей работы и
    событий.
    """

    start: datetime = Field(
        description="Начало периода, включительно, по времени Тюмени.",
        examples=["2030-07-01T00:00:00+05:00"],
    )
    end_exclusive: datetime = Field(
        description=(
            "Правая граница периода. События ровно в этот момент уже относятся к "
            "следующему периоду."
        ),
        examples=["2030-07-13T00:00:00+05:00"],
    )
    as_of: datetime = Field(description="Время формирования снимка отчёта.")
    currency: str = Field(
        description="Валюта денежных значений по ISO 4217.", examples=["RUB"]
    )
    duration_unit: str = Field(
        description="Единица измерения средних длительностей.", examples=["seconds"]
    )
    filters: dict = Field(
        description="Применённые календарные границы и поле периода для продаж.",
        examples=[{"date_by": "completed", "start": "2030-07-01", "end": "2030-07-12"}],
    )
    current: dict[str, int] = Field(
        description=(
            "Текущие незавершённые заказы по статусам, независимо от отчётного периода."
        ),
        examples=[{"pending": 2, "cooking": 1}],
    )
    orders: int = Field(
        description="Число заказов, завершённых за выбранный период.", examples=[2]
    )
    revenue: Decimal = Field(
        description="Выручка за завершённые заказы с доставкой, в рублях.",
        examples=["1000.00"],
    )
    average: Decimal = Field(
        description="Средний чек завершённых заказов с доставкой, в рублях.",
        examples=["500.00"],
    )
    source: list[RevenueGroupResponse] = Field(
        description="Разбивка завершений и выручки по источнику заказа."
    )
    method: list[RevenueGroupResponse] = Field(
        description="Разбивка по способу получения."
    )
    payment: list[RevenueGroupResponse] = Field(
        description="Разбивка по фактически использованному способу оплаты."
    )
    hour: list[RevenueGroupResponse] = Field(
        description="Завершения и выручка по часам в часовом поясе Тюмени."
    )
    day: list[RevenueGroupResponse] = Field(
        description="Завершения и выручка по календарным дням Тюмени."
    )
    operator: list[RevenueGroupResponse] = Field(
        description="Завершения и выручка по закреплённому оператору."
    )
    products: list[ProductRevenueResponse] = Field(
        description=(
            "Продажи позиций в завершённых заказах. Компоненты наборов не "
            "прибавляются отдельно."
        )
    )
    courier_cash: list[CourierCashResponse] = Field(
        description="Фактические наличные по назначенным курьерам."
    )
    payments_by_staff: list[StaffPaymentResponse] = Field(
        description="Оплаты по сотрудникам, зафиксировавшим выдачу или доставку."
    )
    repeat_customers: int = Field(
        description=(
            "Число аккаунтов с двумя и более завершёнными заказами за этот период."
        ),
        examples=[1],
    )
    staff: list[dict] = Field(
        description=(
            "Действия сотрудников за период. Поля каждой записи: author, author_role, "
            "action и actions."
        )
    )
    cancelled: list[dict] = Field(
        description=(
            "Отмены по причинам за период. Поля каждой записи: reason и orders."
        ),
        examples=[[{"reason": "Покупатель попросил отменить", "orders": 1}]],
    )
    load: list[dict] = Field(
        description=(
            "Созданные заказы по локальным часам. Поля каждой записи: hour и orders."
        ),
        examples=[[{"hour": "2030-07-12T18:00:00", "orders": 3}]],
    )
    confirmation: float | None = Field(
        description=(
            "Среднее время от создания до подтверждения завершённых заказов, в "
            "секундах. null при отсутствии данных."
        ),
        examples=[180.0],
    )
    cooking: float | None = Field(
        description=(
            "Среднее время от начала приготовления до готовности завершённых заказов, "
            "в секундах. null при отсутствии данных."
        ),
        examples=[900.0],
    )
    delivery: float | None = Field(
        description=(
            "Среднее время от назначения доставки до её завершения, в секундах. null "
            "при отсутствии данных."
        ),
        examples=[1200.0],
    )
    call_wait: float | None = Field(
        description=(
            "Среднее время от создания заказа на сайте до первого взятия в работу, в "
            "секундах. Выборка по дате создания."
        ),
        examples=[120.0],
    )


class AuditEntryResponse(BaseModel):
    """Запись административного аудита."""

    id: int = Field(description="Порядковый идентификатор записи.")
    author: UUID = Field(description="UUID автора изменения.")
    at: datetime = Field(description="Момент изменения.")
    target: str = Field(
        description="Тип и идентификатор изменённого объекта.",
        examples=["product/0190aabb-1234-7000-8000-0123456789ab"],
    )
    change: dict = Field(
        description="Структура изменения. Ключи зависят от объекта и операции.",
        examples=[{"available": [True, False]}],
    )
    reason: str | None = Field(description="Причина изменения, если была указана.")


class OrderHistoryResponse(BaseModel):
    """Страница заказов текущего покупателя."""

    items: list[OrderSummaryResponse] = Field(
        description="Краткие карточки собственных заказов."
    )
    counts: dict[str, int] = Field(description="Количество заказов по группам истории.")
    total: int = Field(
        description="Число заказов, подходящих под фильтр, до пагинации."
    )
