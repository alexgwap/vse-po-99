from decimal import Decimal

from vse_po_99.domain.cart import CartLine, OrderedLine, PriceChange, repeat_order


def test_repeat_caps_legacy_quantity_and_reports_changes_in_order():
    additions, changes = repeat_order(
        [
            OrderedLine(product="changed", quantity=1200, price=Decimal("200.00")),
            OrderedLine(product="unavailable", quantity=2, price=Decimal("80.00")),
            OrderedLine(product="unchanged", quantity=3, price=Decimal("100.00")),
        ],
        {"changed": Decimal("210.00"), "unchanged": Decimal("100.00")},
    )

    assert additions == [
        CartLine(product="changed", quantity=999),
        CartLine(product="unchanged", quantity=3),
    ]
    assert changes == [
        PriceChange(id="changed", was=Decimal("200.00"), now=Decimal("210.00")),
        PriceChange(id="unavailable", was=Decimal("80.00"), now=None),
    ]
