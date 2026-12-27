from dataclasses import asdict
from decimal import Decimal

import pytest

from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleError
from vse_po_99.domain.order import FulfillmentMethod, OrderStatus
from vse_po_99.domain.restaurant import PaymentMethod

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("role", [Role.OPERATOR, Role.CHEF, Role.COURIER, Role.ADMIN])
@pytest.mark.parametrize(
    ("status", "method", "operator", "courier", "staff", "admin"),
    [
        ("pending", "delivery", None, None, "claim cancel edit", "claim cancel edit"),
        (
            "pending",
            "delivery",
            "me",
            None,
            "release missed confirm cancel edit",
            "release missed confirm cancel edit",
        ),
        (
            "pending",
            "delivery",
            "other",
            None,
            "cancel edit",
            "release missed confirm cancel edit",
        ),
        ("confirmed", "delivery", None, None, "cook cancel edit", "cook cancel edit"),
        ("cooking", "delivery", None, None, "ready", "ready cancel edit"),
        ("ready", "pickup", None, None, "issue", "issue cancel edit"),
        ("ready", "delivery", None, None, "dispatch", "dispatch cancel edit"),
        ("delivering", "delivery", None, "me", "complete", "complete cancel edit"),
        ("delivering", "delivery", None, "other", "", "complete cancel edit"),
        ("completed", "delivery", None, "me", "", ""),
        ("cancelled", "pickup", None, None, "", ""),
    ],
)
def test_orders_advertise_only_permitted_actions(
    order_factory,
    status,
    method,
    operator,
    courier,
    staff,
    admin,
    role,
):
    order = order_factory.build(
        status=OrderStatus(status),
        method=FulfillmentMethod(method),
        operator=operator,
        courier=courier,
    )
    expected = admin if role == Role.ADMIN else staff
    assert {action.value for action in order.actions("me", role)} == set(
        expected.split()
    )


@pytest.mark.parametrize("status", list(OrderStatus))
def test_customer_cannot_request_staff_actions(order_factory, status):
    with pytest.raises(RuleError, match=r"^staff_required$"):
        order_factory.build(status=status).actions("me", Role.CUSTOMER)


@pytest.mark.parametrize(
    ("command", "action"), [("release", "release"), ("missed_call", "missed")]
)
def test_release_and_missed_free_order_for_next_operator(
    order_factory, command, action
):
    order = order_factory.build(operator="operator")
    event = getattr(order, command)("operator", Role.OPERATOR)
    assert (event.action, event.author, event.status) == (action, "operator", "pending")
    assert order.operator is None
    assert order.claim("next", Role.CHEF).author == "next"
    assert order.operator == "next"


@pytest.mark.parametrize(
    ("state", "method", "command", "owner"),
    [
        ("ready", "pickup", "issue_pickup", None),
        ("delivering", "delivery", "complete_delivery", "me"),
    ],
)
@pytest.mark.parametrize(
    ("paid", "actual", "success"),
    [
        pytest.param(True, PaymentMethod.TERMINAL, True, id="terminal"),
        pytest.param(False, PaymentMethod.CASH, False, id="unpaid"),
        pytest.param(True, PaymentMethod.TRANSFER, False, id="method-disabled"),
    ],
)
def test_completion_requires_actual_allowed_payment(
    order_factory,
    state,
    method,
    command,
    owner,
    paid,
    actual,
    success,
):
    baseline = order_factory.build()
    from dataclasses import replace

    order = order_factory.build(
        status=OrderStatus(state),
        method=FulfillmentMethod(method),
        courier=owner,
        payment=PaymentMethod.CASH,
        settings=replace(
            baseline.settings, payments=[PaymentMethod.CASH, PaymentMethod.TERMINAL]
        ),
    )
    finish = getattr(order, command)
    before = asdict(order)
    if success:
        event = finish("me", Role.COURIER, paid=paid, actual=actual)
        assert event.status == OrderStatus.COMPLETED
        assert order.payment == PaymentMethod.CASH
        assert order.actual == actual
    else:
        with pytest.raises(RuleError, match=r"^payment_required$"):
            finish("me", Role.COURIER, paid=paid, actual=actual)
        assert asdict(order) == before


def test_dispatched_order_cannot_be_changed_to_pickup(order_factory):
    order = order_factory.build(status=OrderStatus.DELIVERING, courier="other")
    before = asdict(order)
    with pytest.raises(RuleError, match=r"^already_dispatched$"):
        order.edit(
            "me",
            Role.ADMIN,
            method=FulfillmentMethod.PICKUP,
            subtotal=Decimal("950"),
            payment=PaymentMethod.TERMINAL,
            cash=None,
            agreed=True,
            tariff=None,
            custom_fee=None,
            reason="client called",
        )
    assert asdict(order) == before


def test_cancel_is_terminal_and_requires_reason(order_factory):
    order = order_factory.build(status=OrderStatus.COOKING)
    with pytest.raises(RuleError, match=r"^reason_required$"):
        order.cancel("me", Role.ADMIN, reason="")
    assert order.status == OrderStatus.COOKING
    event = order.cancel("me", Role.ADMIN, reason="customer called")
    assert (event.author, event.action, event.status) == ("me", "cancel", "cancelled")
    assert not order.actions("me", Role.ADMIN)
