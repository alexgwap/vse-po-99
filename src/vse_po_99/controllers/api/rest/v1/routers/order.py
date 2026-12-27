from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Header, Path, Query
from pydantic import (
    Field,
    TypeAdapter,
)

from vse_po_99.application.dto.order import (
    CancelOrderDto,
    CompleteOrderDto,
    ConfirmOrderDto,
    CreateOrderDto,
    EditOrderDto,
    OrderVersionDto,
)
from vse_po_99.application.interactors.order import (
    CancelOrderInteractor,
    ClaimOrderInteractor,
    CompleteDeliveryInteractor,
    ConfirmOrderInteractor,
    CreateOrderInteractor,
    DispatchOrderInteractor,
    DispatchOrdersInteractor,
    EditOrderInteractor,
    GetOrderInteractor,
    GetStaffOrderInteractor,
    IssuePickupInteractor,
    MarkOrderReadyInteractor,
    RecordMissedCallInteractor,
    ReleaseOrderInteractor,
    StartCookingInteractor,
)
from vse_po_99.controllers.api.rest.v1.dependencies.auth import (
    CurrentUserDep,
    OptionalUserDep,
)
from vse_po_99.controllers.api.rest.v1.dependencies.guest_cart import (
    ExistingGuestCartDep,
    GuestCartDep,
)
from vse_po_99.controllers.api.rest.v1.schemas.common import (
    error_responses,
)
from vse_po_99.controllers.api.rest.v1.schemas.order import (
    CancelOrderRequest,
    CompleteOrderRequest,
    ConfirmOrderRequest,
    CreateOrderRequest,
    DispatchErrorResponse,
    DispatchOrderRequest,
    DispatchSuccessResponse,
    EditOrderRequest,
    OrderQuoteResponse,
    OrderResponse,
    OrderVersionRequest,
    PhoneOrderRequest,
    StaffOrderResponse,
)

orders_router = APIRouter(
    tags=["order"], route_class=DishkaRoute, responses=error_responses
)
staff_orders_router = APIRouter(
    tags=["order"], route_class=DishkaRoute, responses=error_responses
)

OrderId = Annotated[
    UUID, Path(description="UUID заказа. Используйте id из карточки заказа.")
]

_phone_order_response: TypeAdapter[StaffOrderResponse | OrderQuoteResponse] = (
    TypeAdapter(StaffOrderResponse | OrderQuoteResponse)
)
_dispatch_response = TypeAdapter(list[DispatchSuccessResponse | DispatchErrorResponse])

Key = Annotated[
    str,
    Header(
        alias="Idempotency-Key",
        min_length=8,
        max_length=128,
        description=(
            "Один ключ на попытку оформления. При потере ответа повторите запрос "
            "с тем же ключом и телом, чтобы получить карточку созданного заказа. "
            "Для нового заказа создайте новый ключ."
        ),
    ),
]


@orders_router.post(
    "/orders", response_model=OrderResponse, summary="Оформить заказ с сайта"
)
async def checkout(
    body: CreateOrderRequest,
    key: Key,
    user: OptionalUserDep,
    guest_cart_id: GuestCartDep,
    interactor: FromDishka[CreateOrderInteractor],
):
    return OrderResponse.model_validate(
        await interactor(
            CreateOrderDto(**body.checkout_fields()),
            key,
            user,
            guest_cart_id=guest_cart_id,
        ),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders",
    response_model=StaffOrderResponse | OrderQuoteResponse,
    summary="Рассчитать или создать телефонный заказ",
)
async def phone_order(
    body: PhoneOrderRequest,
    key: Key,
    user: CurrentUserDep,
    interactor: FromDishka[CreateOrderInteractor],
    preview: Annotated[
        bool,
        Query(description="Только рассчитать стоимость, без создания заказа."),
    ] = False,
):
    result = await interactor(body.to_dto(), key, user, preview=preview)
    return _phone_order_response.validate_python(result, from_attributes=True)


@orders_router.get(
    "/orders/{oid}", response_model=OrderResponse, summary="Получить свой заказ"
)
async def customer_order(
    oid: OrderId,
    user: OptionalUserDep,
    guest_cart_id: ExistingGuestCartDep,
    interactor: FromDishka[GetOrderInteractor],
):
    return OrderResponse.model_validate(
        await interactor(str(oid), user, guest_cart_id), from_attributes=True
    )


@staff_orders_router.get(
    "/orders/{oid}",
    response_model=StaffOrderResponse,
    summary="Получить рабочую карточку заказа",
)
async def staff_order(
    oid: OrderId, user: CurrentUserDep, interactor: FromDishka[GetStaffOrderInteractor]
):
    return StaffOrderResponse.model_validate(
        await interactor(str(oid), user), from_attributes=True
    )


@staff_orders_router.post(
    "/orders/{oid}/edit",
    response_model=StaffOrderResponse,
    summary="Сохранить новую редакцию заказа",
)
async def edit(
    oid: OrderId,
    body: EditOrderRequest,
    user: CurrentUserDep,
    interactor: FromDishka[EditOrderInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(
            EditOrderDto(
                id=str(oid),
                order=body.order.to_dto(),
                **body.model_dump(exclude={"order"}),
            ),
            user,
        ),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/dispatch",
    response_model=list[DispatchSuccessResponse | DispatchErrorResponse],
    summary="Назначить курьера на несколько заказов",
)
async def take_many(
    items: Annotated[
        list[DispatchOrderRequest],
        Field(
            min_length=1,
            max_length=20,
            description=(
                "Заказы для назначения курьера. Результат возвращается для каждого "
                "заказа отдельно, поэтому часть операций может завершиться успешно."
            ),
        ),
    ],
    user: CurrentUserDep,
    interactor: FromDishka[DispatchOrdersInteractor],
):
    results = await interactor(
        [OrderVersionDto(id=str(item.id), version=item.version) for item in items],
        user,
    )
    return _dispatch_response.validate_python(results, from_attributes=True)


@staff_orders_router.post(
    "/orders/{oid}/claim",
    response_model=StaffOrderResponse,
    summary="Взять заказ в работу",
)
async def claim(
    oid: OrderId,
    body: OrderVersionRequest,
    user: CurrentUserDep,
    interactor: FromDishka[ClaimOrderInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(OrderVersionDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/release",
    response_model=StaffOrderResponse,
    summary="Освободить заказ",
)
async def release(
    oid: OrderId,
    body: OrderVersionRequest,
    user: CurrentUserDep,
    interactor: FromDishka[ReleaseOrderInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(OrderVersionDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/missed",
    response_model=StaffOrderResponse,
    summary="Записать неудачную попытку звонка",
)
async def missed(
    oid: OrderId,
    body: OrderVersionRequest,
    user: CurrentUserDep,
    interactor: FromDishka[RecordMissedCallInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(OrderVersionDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/confirm",
    response_model=StaffOrderResponse,
    summary="Подтвердить заказ после согласования",
)
async def confirm(
    oid: OrderId,
    body: ConfirmOrderRequest,
    user: CurrentUserDep,
    interactor: FromDishka[ConfirmOrderInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(ConfirmOrderDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/cook",
    response_model=StaffOrderResponse,
    summary="Начать приготовление",
)
async def cook(
    oid: OrderId,
    body: OrderVersionRequest,
    user: CurrentUserDep,
    interactor: FromDishka[StartCookingInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(OrderVersionDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/ready",
    response_model=StaffOrderResponse,
    summary="Отметить готовность",
)
async def ready(
    oid: OrderId,
    body: OrderVersionRequest,
    user: CurrentUserDep,
    interactor: FromDishka[MarkOrderReadyInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(OrderVersionDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/dispatch",
    response_model=StaffOrderResponse,
    summary="Назначить курьера",
)
async def dispatch(
    oid: OrderId,
    body: OrderVersionRequest,
    user: CurrentUserDep,
    interactor: FromDishka[DispatchOrderInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(OrderVersionDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/complete",
    response_model=StaffOrderResponse,
    summary="Завершить доставку и зафиксировать оплату",
)
async def complete(
    oid: OrderId,
    body: CompleteOrderRequest,
    user: CurrentUserDep,
    interactor: FromDishka[CompleteDeliveryInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(CompleteOrderDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/issue",
    response_model=StaffOrderResponse,
    summary="Выдать самовывоз и зафиксировать оплату",
)
async def issue(
    oid: OrderId,
    body: CompleteOrderRequest,
    user: CurrentUserDep,
    interactor: FromDishka[IssuePickupInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(CompleteOrderDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )


@staff_orders_router.post(
    "/orders/{oid}/cancel",
    response_model=StaffOrderResponse,
    summary="Отменить заказ",
)
async def cancel(
    oid: OrderId,
    body: CancelOrderRequest,
    user: CurrentUserDep,
    interactor: FromDishka[CancelOrderInteractor],
):
    return StaffOrderResponse.model_validate(
        await interactor(CancelOrderDto(id=str(oid), **body.model_dump()), user),
        from_attributes=True,
    )
