from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
)

from vse_po_99.application.dto.address import AddressDto
from vse_po_99.application.dto.cart import CartItemDto
from vse_po_99.application.dto.order import PhoneOrderDto
from vse_po_99.controllers.api.rest.v1.schemas.address import (
    AddressRequest,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    Money,
    Phone,
    ProductQuantityRequest,
    RequestModel,
)
from vse_po_99.controllers.api.rest.v1.schemas.product import (
    PortionResponse,
)
from vse_po_99.domain.order import (
    FulfillmentMethod,
)
from vse_po_99.domain.restaurant import PaymentMethod


class CreateOrderRequest(RequestModel):
    """
    Оформление корзины с сайта. Стоимость товаров рассчитывается по каталогу на
    сервере.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Анна",
                    "phone": "+79001234567",
                    "method": "pickup",
                    "payment": "terminal",
                    "consent": True,
                },
                {
                    "name": "Анна",
                    "phone": "89001234567",
                    "method": "delivery",
                    "address": {"city": "Тюмень", "street": "Тестовая", "house": "7"},
                    "payment": "cash",
                    "cash": "1000.00",
                    "consent": True,
                },
            ]
        }
    )

    name: str = Field(
        description="Имя, по которому сотрудник обращается к покупателю.",
        examples=["Анна"],
    )
    phone: Phone = Field(description="Телефон для согласования заказа и получения.")
    method: FulfillmentMethod = Field(
        description="Способ получения заказа.", examples=["pickup"]
    )
    address: AddressRequest | None = Field(
        None,
        description="Ручной адрес доставки. Для доставки укажите его либо address_id.",
    )
    address_id: UUID | None = Field(
        None,
        description=(
            "UUID своего сохранённого адреса. Используется вместо ручного адреса."
        ),
    )
    kitchen_note: str | None = Field(
        None, description="Пожелания к приготовлению.", examples=["Без васаби"]
    )
    courier_note: str | None = Field(
        None,
        description="Инструкции о передаче заказа курьером.",
        examples=["Позвоните у входа"],
    )
    payment: PaymentMethod = Field(
        description="Предпочтительный способ оплаты при получении.",
        examples=["terminal"],
    )
    cash: Money | None = Field(
        None,
        description="Номинал купюры в рублях для оплаты наличными со сдачей.",
        examples=["1000.00"],
    )
    exact: bool = Field(False, description="Покупатель платит наличными без сдачи.")
    consent: bool = Field(
        description="Согласие на обработку данных. Для оформления требуется true.",
        examples=[True],
    )
    desired: AwareDatetime | None = Field(
        None,
        description=(
            "Желаемое время получения с UTC-смещением. null означает «как можно "
            "скорее»."
        ),
        examples=["2030-07-12T19:00:00+05:00"],
    )

    def checkout_fields(self) -> dict:
        return self.model_dump(exclude={"address", "address_id", "items"}) | {
            "address": AddressDto(**self.address.model_dump())
            if self.address
            else None,
            "address_id": str(self.address_id) if self.address_id else None,
        }


class PhoneOrderRequest(CreateOrderRequest):
    """
    Заказ, который сотрудник формирует по указанным позициям во время разговора с
    покупателем. Укажите адрес вручную при доставке и не передавайте address_id.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Анна",
                    "phone": "+79001234567",
                    "method": "pickup",
                    "payment": "terminal",
                    "consent": True,
                    "items": [
                        {"id": "0190aabb-1234-7000-8000-0123456789ab", "quantity": 2}
                    ],
                }
            ]
        }
    )

    items: list[ProductQuantityRequest] = Field(
        min_length=1,
        max_length=100,
        description="Товары и их количества. Цены подставляет сервер.",
    )

    def to_dto(self) -> PhoneOrderDto:
        return PhoneOrderDto(
            **self.checkout_fields(),
            items=tuple(
                CartItemDto(id=str(item.id), quantity=item.quantity)
                for item in self.items
            ),
        )


class OrderVersionRequest(RequestModel):
    """Условие изменения заказа с оптимистической проверкой версии."""

    version: int = Field(
        gt=0,
        description=(
            "Текущая версия из карточки заказа. Если она изменилась, команда "
            "возвращает 409 stale_version."
        ),
        examples=[3],
    )


class AgreementRequest(OrderVersionRequest):
    """Данные для согласования условий получения."""

    agreed: bool = Field(description="Сотрудник согласовал условия с покупателем.")
    tariff: str | None = Field(
        None,
        description="Ключ тарифа из условий заказа. Для самовывоза тариф не нужен.",
        examples=["8"],
    )
    custom_fee: Money | None = Field(
        None,
        description=(
            "Индивидуальная стоимость доставки в рублях. Требует согласования и "
            "причины."
        ),
        examples=["230.00"],
    )
    reason: str | None = Field(
        None, description="Причина индивидуального тарифа или изменения заказа."
    )


class ConfirmOrderRequest(AgreementRequest):
    """
    Подтверждение после согласования заказа. Для просроченного предзаказа укажите новый
    срок или явно выберите «как можно скорее».
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"version": 3, "agreed": True},
                {
                    "version": 3,
                    "agreed": True,
                    "tariff": "8",
                    "as_soon_as_possible": True,
                },
                {
                    "version": 3,
                    "agreed": True,
                    "tariff": "8",
                    "receive_at": "2030-07-12T19:30:00+05:00",
                },
            ]
        }
    )

    receive_at: AwareDatetime | None = Field(
        None,
        description=(
            "Новое согласованное время получения с UTC-смещением. Передавайте "
            "отдельно от as_soon_as_possible."
        ),
        examples=["2030-07-12T19:30:00+05:00"],
    )
    as_soon_as_possible: bool = Field(
        False,
        description=(
            "Явно согласовать получение как можно скорее, сбросив ранее "
            "запланированное время. Передавайте без receive_at."
        ),
    )


class EditOrderRequest(AgreementRequest):
    """Новая редакция заказа и условия её согласования."""

    order: PhoneOrderRequest = Field(
        description="Полный состав и параметры заказа после редактирования."
    )
    reason: str = Field(
        description="Причина редактирования для истории заказа.",
        examples=["Покупатель изменил состав"],
    )


class CompleteOrderRequest(OrderVersionRequest):
    """Фиксация выдачи или завершения доставки и полученной оплаты."""

    actual: PaymentMethod = Field(
        description=(
            "Фактически использованный способ оплаты. Может отличаться от заявленного."
        ),
        examples=["terminal"],
    )
    paid: bool = Field(
        description=(
            "Подтверждение, что оплата получена. Для завершения требуется true."
        ),
        examples=[True],
    )


class CancelOrderRequest(OrderVersionRequest):
    """Отмена с записью причины в историю."""

    reason: str = Field(
        description="Причина отмены заказа.", examples=["Покупатель попросил отменить"]
    )


class DispatchOrderRequest(OrderVersionRequest):
    """Один заказ в пакетной команде назначения курьера."""

    id: UUID = Field(description="UUID заказа.")


class KitchenItemResponse(BaseModel):
    """Позиция заказа для кухни с названием и снимком рецепта."""

    name: str = Field(
        description="Название позиции, сохранённое в заказе.",
        examples=["Сет «Классический»"],
    )
    quantity: int = Field(
        description="Число заказанных единиц или наборов.", examples=[2]
    )
    parts: list[PortionResponse] = Field(
        description=(
            "Снимок компонентов набора. В кухонной очереди их количество уже умножено "
            "на число наборов."
        )
    )


class OrderItemResponse(KitchenItemResponse):
    """Снимок товарной строки заказа."""

    product: UUID = Field(description="UUID исходного товара каталога.")
    price: Decimal = Field(
        description="Сохранённая цена одной единицы позиции в рублях.",
        examples=["350.25"],
    )


class OrderSummaryResponse(BaseModel):
    """Краткая карточка заказа."""

    id: UUID = Field(description="Внутренний UUID заказа для API.")
    number: int = Field(
        description="Короткий номер заказа для общения с покупателем.", examples=[123]
    )
    status: str = Field(description="Текущее состояние заказа.", examples=["pending"])
    desired: datetime | None = Field(
        description=(
            "Желаемое или согласованное время получения. null означает, что точный "
            "срок не задан."
        )
    )
    method: str = Field(description="Способ получения заказа.", examples=["delivery"])
    created: datetime = Field(description="Время создания заказа в ISO 8601.")
    updated_at: datetime = Field(
        description="Время последнего сохранённого изменения в ISO 8601."
    )
    version: int = Field(
        description="Текущая версия для следующей команды сотрудника.", examples=[3]
    )
    preorder: bool = Field(
        description="Признак заказа с запланированным временем получения."
    )


class OrderResponse(OrderSummaryResponse):
    """Карточка заказа для покупателя."""

    subtotal: Decimal = Field(
        description="Стоимость товаров в рублях без доставки.", examples=["700.50"]
    )
    fee: Decimal | None = Field(
        description=(
            "Стоимость доставки в рублях. null до согласования доставки, ноль для "
            "самовывоза."
        ),
        examples=["200.00"],
    )
    total: Decimal | None = Field(
        description=(
            "Товары и согласованная доставка в рублях. null, если тариф ещё не "
            "согласован."
        ),
        examples=["900.50"],
    )
    payment: str = Field(
        description="Заявленный покупателем способ оплаты.", examples=["cash"]
    )
    actual: str | None = Field(
        description="Фактический способ оплаты. null, пока оплата не зафиксирована.",
        examples=["terminal"],
    )
    items: list[OrderItemResponse] = Field(
        description="Позиции с сохранёнными ценами и составом."
    )
    restaurant_phone: str = Field(
        description="Телефон ресторана, по которому можно связаться по заказу."
    )
    pickup_point: str = Field(description="Адрес точки выдачи.")
    callback: datetime | None = Field(
        description="Ориентир для обратного звонка после открытия. null, если его нет."
    )
    notice: str = Field(description="Памятка покупателю об изменении и отмене заказа.")


class QueueOrderResponse(OrderSummaryResponse):
    """Поля рабочего заказа, общие для всех экранов очередей."""

    operator: UUID | None = Field(
        description="UUID ответственного оператора, если заказ закреплён."
    )
    courier: UUID | None = Field(
        description="UUID назначенного курьера, если назначение выполнено."
    )
    actions: list[str] = Field(
        description="Команды, доступные текущему сотруднику при данной версии заказа.",
        examples=[["claim", "edit", "cancel"]],
    )


class KitchenResponse(QueueOrderResponse):
    """Рабочая карточка кухни с составом и пожеланиями к приготовлению."""

    kitchen_note: str | None = Field(
        description="Пожелания покупателя или сотрудника для кухни."
    )
    items: list[KitchenItemResponse] = Field(
        description=(
            "Позиции для приготовления. Для наборов количество компонентов рассчитано "
            "на всю строку."
        )
    )


class DeliveryResponse(QueueOrderResponse):
    """Карточка с данными, необходимыми для доставки заказа."""

    phone: str = Field(
        description="Телефон для связи с покупателем.", examples=["+79001234567"]
    )
    address: dict | None = Field(
        description=(
            "Снимок адреса доставки в заказе. Для самовывоза адрес покупателя "
            "отсутствует."
        ),
        examples=[{"city": "Тюмень", "street": "Пермякова", "house": "7Б"}],
    )
    name: str = Field(description="Имя для связи с покупателем.", examples=["Анна"])
    payment: str = Field(
        description="Предпочтительный способ оплаты при оформлении.", examples=["cash"]
    )
    cash: Decimal | None = Field(
        description="Купюра для расчёта сдачи, в рублях. null при отсутствии номинала.",
        examples=["1000.00"],
    )
    subtotal: Decimal = Field(
        description="Сумма товарных позиций в рублях.", examples=["700.50"]
    )
    fee: Decimal | None = Field(
        description=(
            "Согласованная плата за доставку в рублях, либо null до согласования."
        ),
        examples=["200.00"],
    )
    total: Decimal | None = Field(
        description="Итог в рублях, либо null до согласования тарифа.",
        examples=["900.50"],
    )
    courier_note: str | None = Field(description="Пожелания и инструкции курьеру.")
    route: str | None = Field(
        None, description="Ссылка на маршрут, если его удалось построить по адресу."
    )
    change: Decimal | None = Field(
        None,
        description="Расчётная сдача в рублях. null, когда сдача не рассчитывается.",
        examples=["99.50"],
    )


class OperatorResponse(DeliveryResponse):
    """Карточка рабочего заказа для оператора."""

    attempts: int = Field(
        description="Число зафиксированных попыток дозвона без ответа.", examples=[1]
    )
    source: str = Field(description="Канал создания заказа.", examples=["site"])
    kitchen_note: str | None = Field(description="Пожелания к приготовлению.")
    actual: str | None = Field(
        description="Фактический способ оплаты после завершения или выдачи."
    )


class StaffOrderResponse(OperatorResponse):
    """Полная рабочая карточка заказа со снимками строк и историей."""

    history: list[dict] = Field(
        description=(
            "События по возрастанию версии. Поля каждой записи: ticket, version, "
            "author, author_role, at, action и details. При редактировании details "
            "содержит снимки редакций."
        ),
        examples=[
            [
                {
                    "ticket": "0190aabb-1234-7000-8000-0123456789ab",
                    "version": 2,
                    "author": "0190aabb-4321-7000-8000-0123456789ab",
                    "author_role": "OPERATOR",
                    "at": "2030-07-12T13:50:00Z",
                    "action": "claim",
                    "details": {},
                }
            ]
        ],
    )
    items: list[OrderItemResponse] = Field(
        description="Текущая редакция товарных строк со снимками цены и состава."
    )


class OrderQuoteResponse(BaseModel):
    """Предварительный расчёт телефонного заказа без сохранения."""

    items: list[OrderItemResponse] = Field(
        description="Позиции и цены, использованные для расчёта."
    )
    subtotal: Decimal = Field(
        description="Стоимость товаров, в рублях.", examples=["700.50"]
    )
    fee: Decimal | None = Field(
        description="Ноль для самовывоза, null для доставки до согласования.",
        examples=[None],
    )


class DispatchSuccessResponse(BaseModel):
    """Успешное назначение курьера по одной позиции пакетной команды."""

    id: UUID = Field(description="UUID изменённого заказа.")
    version: int = Field(
        description="Новая версия заказа после назначения.", examples=[5]
    )


class DispatchErrorResponse(BaseModel):
    """Результат по заказу, который не удалось назначить курьеру."""

    id: UUID = Field(description="UUID заказа из команды.")
    error: str = Field(
        description="Код ошибки этого заказа.", examples=["stale_version"]
    )
