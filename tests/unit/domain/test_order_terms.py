from dataclasses import replace
from datetime import datetime
from decimal import Decimal

import pytest

from vse_po_99.config.restaurant import default_restaurant_settings
from vse_po_99.domain import order as order_module
from vse_po_99.domain.access import Role
from vse_po_99.domain.errors import RuleError
from vse_po_99.domain.order import OrderAction, OrderStatus
from vse_po_99.domain.restaurant import TYUMEN, PaymentMethod

pytestmark = pytest.mark.unit


def test_night_and_exception():
    rules = replace(default_restaurant_settings(), exceptions={"2026-12-22": None})
    night = datetime(2026, 12, 21, 23, tzinfo=TYUMEN)

    assert rules.callback(night) == datetime(2026, 12, 23, 10, tzinfo=TYUMEN)
    with pytest.raises(RuleError, match=r"^outside_hours$"):
        rules.check_time(night, datetime(2026, 12, 22, 12, tzinfo=TYUMEN))


def test_pending_cannot_skip_to_cooking(order_factory):
    order = order_factory.build()

    with pytest.raises(RuleError, match=r"^invalid_action$"):
        order.start_cooking("chef", Role.CHEF)

    assert order.status == OrderStatus.PENDING
    assert order.operator is None


def test_insufficient_cash_leaves_order_pending(order_factory):
    order = order_factory.build(
        operator="chef", payment=PaymentMethod.CASH, cash=Decimal("997.99")
    )

    with pytest.raises(RuleError, match=r"^insufficient_cash$"):
        order.confirm("chef", Role.CHEF, tariff="8", agreed=True)

    assert order.status == OrderStatus.PENDING
    assert order.fee is None
    assert order.operator == "chef"


@pytest.mark.parametrize(
    ("tariff", "custom_fee", "error"),
    [
        pytest.param("unknown", None, "tariff_required", id="unknown-tariff"),
        pytest.param(
            "8", Decimal("300.00"), "choose_one_tariff", id="both-tariff-and-custom"
        ),
    ],
)
def test_invalid_tariff_does_not_confirm(order_factory, tariff, custom_fee, error):
    order = order_factory.build(operator="chef")

    with pytest.raises(RuleError, match=f"^{error}$"):
        order.confirm(
            "chef", Role.CHEF, agreed=True, tariff=tariff, custom_fee=custom_fee
        )

    assert order.status == OrderStatus.PENDING
    assert order.fee is None


@pytest.fixture
def fixed_order_time(monkeypatch):
    now = datetime(2026, 12, 22, 18, tzinfo=TYUMEN)

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz)

    monkeypatch.setattr(order_module, "datetime", FixedDateTime)
    return now


def test_expired_preorder_requires_explicit_choice(order_factory, fixed_order_time):
    expired = fixed_order_time.replace(hour=17)
    order = order_factory.build(operator="chef", desired=expired)

    with pytest.raises(RuleError, match=r"^preorder_time_expired$"):
        order.confirm("chef", Role.CHEF, agreed=True, tariff="8")

    assert order.status == OrderStatus.PENDING
    assert order.desired == expired
    assert order.fee is None


@pytest.mark.parametrize("resolution", ["asap", "reschedule", "ordinary"])
def test_confirm_receiving_choice(order_factory, fixed_order_time, resolution):
    expired = fixed_order_time.replace(hour=17)
    future = fixed_order_time.replace(hour=19)
    order = order_factory.build(
        operator="chef", desired=None if resolution == "ordinary" else expired
    )

    event = order.confirm(
        "chef",
        Role.CHEF,
        agreed=True,
        tariff="8",
        receive_at=future if resolution == "reschedule" else None,
        as_soon_as_possible=resolution == "asap",
    )

    assert event.action == OrderAction.CONFIRM
    assert event.author == "chef"
    assert order.status == OrderStatus.CONFIRMED
    assert order.desired == (future if resolution == "reschedule" else None)
    assert order.fee == Decimal("200.00")
