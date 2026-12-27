from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleCode, require
from vse_po_99.domain.restaurant import (  # noqa: TC001 - Polyfactory reads this annotation
    PaymentMethod,
    RestaurantSettings,
)


class FulfillmentMethod(StrEnum):
    DELIVERY = "delivery"
    PICKUP = "pickup"


class OrderStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COOKING = "cooking"
    READY = "ready"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class OrderAction(StrEnum):
    CREATED = "created"
    CLAIM = "claim"
    RELEASE = "release"
    MISSED = "missed"
    CONFIRM = "confirm"
    EDIT = "edit"
    COOK = "cook"
    READY = "ready"
    DISPATCH = "dispatch"
    COMPLETE = "complete"
    ISSUE = "issue"
    CANCEL = "cancel"


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderChanged:
    action: OrderAction
    author: str | None
    status: OrderStatus
    at: datetime


@dataclass(slots=True, kw_only=True)
class Order:
    id: str
    version: int
    settings: RestaurantSettings
    method: FulfillmentMethod
    subtotal: Decimal
    payment: PaymentMethod
    cash: Decimal | None
    status: OrderStatus = OrderStatus.PENDING
    operator: str | None = None
    courier: str | None = None
    fee: Decimal | None = None
    actual: PaymentMethod | None = None
    desired: datetime | None = None
    created_at: datetime | None = field(default=None, compare=False)
    updated_at: datetime | None = field(default=None, compare=False)

    def actions(self, author_id: str, role: Role) -> list[OrderAction]:
        return available_actions(
            self.method, self.status, self.operator, self.courier, author_id, role
        )

    def _check(self, author_id: str, role: Role, action: OrderAction) -> None:
        require(action in self.actions(author_id, role), RuleCode.INVALID_ACTION)

    def _event(self, author_id: str, action: OrderAction) -> OrderChanged:
        return OrderChanged(
            action=action, author=author_id, status=self.status, at=datetime.now(UTC)
        )

    def claim(self, author_id: str, role: Role) -> OrderChanged:
        self._check(author_id, role, OrderAction.CLAIM)
        self.operator = author_id
        return self._event(author_id, OrderAction.CLAIM)

    def release(self, author_id: str, role: Role) -> OrderChanged:
        self._check(author_id, role, OrderAction.RELEASE)
        self.operator = None
        return self._event(author_id, OrderAction.RELEASE)

    def missed_call(self, author_id: str, role: Role) -> OrderChanged:
        self._check(author_id, role, OrderAction.MISSED)
        self.operator = None
        return self._event(author_id, OrderAction.MISSED)

    def agreed_fee(
        self,
        *,
        agreed: bool,
        tariff: str | None,
        custom_fee: Decimal | None,
        reason: str | None,
    ) -> Decimal:
        require(agreed, RuleCode.AGREEMENT_REQUIRED)
        fee = Decimal(0)
        if self.method == FulfillmentMethod.PICKUP:
            require(not tariff and custom_fee is None, RuleCode.PICKUP_HAS_NO_FEE)
        else:
            require(
                bool(tariff) != (custom_fee is not None), RuleCode.CHOOSE_ONE_TARIFF
            )
            if tariff:
                require(tariff in self.settings.tariffs, RuleCode.TARIFF_REQUIRED)
                fee = self.settings.tariffs[tariff]
            else:
                require(custom_fee and reason, RuleCode.TARIFF_REQUIRED)
                fee = custom_fee or Decimal(0)
        require(
            self.cash is None or self.cash >= self.subtotal + fee,
            RuleCode.INSUFFICIENT_CASH,
        )
        return fee

    def confirm(
        self,
        author_id: str,
        role: Role,
        *,
        agreed: bool,
        tariff: str | None = None,
        custom_fee: Decimal | None = None,
        reason: str | None = None,
        receive_at: datetime | None = None,
        as_soon_as_possible: bool = False,
    ) -> OrderChanged:
        self._check(author_id, role, OrderAction.CONFIRM)
        require(
            not as_soon_as_possible or receive_at is None,
            RuleCode.CONFLICTING_RECEIVE_TIME,
        )
        now = datetime.now(UTC)
        if as_soon_as_possible:
            desired = None
        elif receive_at is not None:
            desired = receive_at
        else:
            desired = self.desired
            require(desired is None or desired >= now, RuleCode.PREORDER_TIME_EXPIRED)
        self.settings.check_time(now, desired)
        self.fee = self.agreed_fee(
            agreed=agreed, tariff=tariff, custom_fee=custom_fee, reason=reason
        )
        self.desired = desired
        self.status = OrderStatus.CONFIRMED
        return self._event(author_id, OrderAction.CONFIRM)

    def edit(
        self,
        author_id: str,
        role: Role,
        *,
        method: FulfillmentMethod,
        subtotal: Decimal,
        payment: PaymentMethod,
        cash: Decimal | None,
        agreed: bool,
        tariff: str | None,
        custom_fee: Decimal | None,
        reason: str,
    ) -> OrderChanged:
        self._check(author_id, role, OrderAction.EDIT)
        require(reason and agreed, RuleCode.AGREEMENT_REQUIRED)
        require(
            self.status != OrderStatus.DELIVERING
            or method == FulfillmentMethod.DELIVERY,
            RuleCode.ALREADY_DISPATCHED,
        )
        proposed = replace(
            self, method=method, subtotal=subtotal, payment=payment, cash=cash
        )
        self.fee = proposed.agreed_fee(
            agreed=agreed, tariff=tariff, custom_fee=custom_fee, reason=reason
        )
        self.method, self.subtotal, self.payment, self.cash = (
            method,
            subtotal,
            payment,
            cash,
        )
        return self._event(author_id, OrderAction.EDIT)

    def start_cooking(self, author_id: str, role: Role) -> OrderChanged:
        self._check(author_id, role, OrderAction.COOK)
        self.status = OrderStatus.COOKING
        return self._event(author_id, OrderAction.COOK)

    def mark_ready(self, author_id: str, role: Role) -> OrderChanged:
        self._check(author_id, role, OrderAction.READY)
        self.status = OrderStatus.READY
        return self._event(author_id, OrderAction.READY)

    def dispatch(self, author_id: str, role: Role) -> OrderChanged:
        self._check(author_id, role, OrderAction.DISPATCH)
        self.courier = author_id
        self.status = OrderStatus.DELIVERING
        return self._event(author_id, OrderAction.DISPATCH)

    def complete_delivery(
        self, author_id: str, role: Role, *, paid: bool, actual: PaymentMethod
    ) -> OrderChanged:
        self._check(author_id, role, OrderAction.COMPLETE)
        self._finish(paid, actual)
        return self._event(author_id, OrderAction.COMPLETE)

    def issue_pickup(
        self, author_id: str, role: Role, *, paid: bool, actual: PaymentMethod
    ) -> OrderChanged:
        self._check(author_id, role, OrderAction.ISSUE)
        self._finish(paid, actual)
        return self._event(author_id, OrderAction.ISSUE)

    def _finish(self, paid: bool, actual: PaymentMethod) -> None:
        require(paid and actual in self.settings.payments, RuleCode.PAYMENT_REQUIRED)
        self.actual = actual
        self.status = OrderStatus.COMPLETED

    def cancel(self, author_id: str, role: Role, *, reason: str) -> OrderChanged:
        self._check(author_id, role, OrderAction.CANCEL)
        require(reason, RuleCode.REASON_REQUIRED)
        self.status = OrderStatus.CANCELLED
        return self._event(author_id, OrderAction.CANCEL)


def validate_checkout(
    rules: RestaurantSettings,
    *,
    method: FulfillmentMethod,
    subtotal: Decimal,
    payment: PaymentMethod,
    cash: Decimal | None,
    exact: bool,
    consent: bool,
    has_address: bool,
    desired: datetime | None,
    existing: bool = False,
) -> None:
    delivery = method == FulfillmentMethod.DELIVERY
    if not existing:
        require(
            not rules.closed and (rules.delivery if delivery else rules.pickup),
            RuleCode.CLOSED,
        )
        require(not rules.preorder_only or desired, RuleCode.PREORDER_ONLY)
    require(consent, RuleCode.CONSENT_REQUIRED)
    require(has_address == delivery, RuleCode.ADDRESS_MISMATCH)
    require(
        subtotal > 0
        and subtotal >= (rules.minimum if delivery else rules.pickup_minimum),
        RuleCode.MINIMUM,
    )
    require(payment in rules.payments, RuleCode.INVALID_PAYMENT)
    if payment == PaymentMethod.CASH:
        require(exact != (cash is not None), RuleCode.CASH_CHOICE)
        require(not cash or cash >= subtotal, RuleCode.INSUFFICIENT_CASH)
    else:
        require(not cash and not exact, RuleCode.UNEXPECTED_CASH)
    rules.check_time(datetime.now(UTC), desired)


def available_actions(
    method: FulfillmentMethod,
    status: OrderStatus,
    operator: str | None,
    courier: str | None,
    author_id: str,
    role: Role,
) -> list[OrderAction]:
    require(role.works, RuleCode.STAFF_REQUIRED)
    admin = role == Role.ADMIN
    result: list[OrderAction] = []
    if status == OrderStatus.PENDING:
        if not operator:
            result.append(OrderAction.CLAIM)
        elif operator == author_id or admin:
            result += [OrderAction.RELEASE, OrderAction.MISSED, OrderAction.CONFIRM]
    if status == OrderStatus.CONFIRMED:
        result.append(OrderAction.COOK)
    if status == OrderStatus.COOKING:
        result.append(OrderAction.READY)
    if status == OrderStatus.READY:
        result.append(
            OrderAction.ISSUE
            if method == FulfillmentMethod.PICKUP
            else OrderAction.DISPATCH
        )
    if status == OrderStatus.DELIVERING and (courier == author_id or admin):
        result.append(OrderAction.COMPLETE)
    if status in (OrderStatus.PENDING, OrderStatus.CONFIRMED) or (
        admin and status not in (OrderStatus.COMPLETED, OrderStatus.CANCELLED)
    ):
        result += [OrderAction.CANCEL, OrderAction.EDIT]
    return result
