from dataclasses import replace
from decimal import Decimal

import pytest

from vse_po_99.config.restaurant import default_restaurant_settings
from vse_po_99.domain.errors import RuleError
from vse_po_99.domain.order import FulfillmentMethod, validate_checkout
from vse_po_99.domain.restaurant import PaymentMethod

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("rules", "values", "error"),
    [
        ({}, {}, None),
        ({"closed": True}, {"existing": True}, None),
        ({"closed": True}, {}, "closed"),
        ({"delivery": False}, {}, "closed"),
        (
            {"pickup": False},
            {"method": FulfillmentMethod.PICKUP, "has_address": False},
            "closed",
        ),
        ({"preorder_only": True}, {}, "preorder_only"),
        ({"preorder_only": True}, {"existing": True}, None),
        ({}, {"consent": False}, "consent_required"),
        ({}, {"has_address": False}, "address_mismatch"),
        ({}, {"method": FulfillmentMethod.PICKUP}, "address_mismatch"),
        ({}, {"subtotal": Decimal("699.99")}, "minimum"),
        (
            {},
            {
                "method": FulfillmentMethod.PICKUP,
                "has_address": False,
                "subtotal": Decimal("0.01"),
            },
            None,
        ),
        (
            {},
            {
                "method": FulfillmentMethod.PICKUP,
                "has_address": False,
                "subtotal": Decimal(0),
            },
            "minimum",
        ),
        ({"payments": [PaymentMethod.TRANSFER]}, {}, "invalid_payment"),
        ({}, {"payment": PaymentMethod.CASH}, "cash_choice"),
        (
            {},
            {"payment": PaymentMethod.CASH, "exact": True, "cash": Decimal("700")},
            "cash_choice",
        ),
        ({}, {"payment": PaymentMethod.CASH, "exact": True}, None),
        (
            {},
            {"payment": PaymentMethod.CASH, "cash": Decimal("699.99")},
            "insufficient_cash",
        ),
        ({}, {"payment": PaymentMethod.CASH, "cash": Decimal("700")}, None),
        ({}, {"cash": Decimal("1000")}, "unexpected_cash"),
        ({}, {"exact": True}, "unexpected_cash"),
    ],
)
def test_checkout_business_rules(rules, values, error):
    settings = replace(default_restaurant_settings(), **rules)
    fields = {
        "method": FulfillmentMethod.DELIVERY,
        "subtotal": Decimal("700.00"),
        "payment": PaymentMethod.TERMINAL,
        "cash": None,
        "exact": False,
        "consent": True,
        "has_address": True,
        "desired": None,
    } | values
    if error is None:
        validate_checkout(settings, **fields)
    else:
        with pytest.raises(RuleError, match=rf"^{error}$"):
            validate_checkout(settings, **fields)
