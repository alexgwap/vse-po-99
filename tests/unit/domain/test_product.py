from decimal import Decimal

import pytest

from vse_po_99.domain.errors import RuleError
from vse_po_99.domain.product import ProductComponent, ProductKind

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("fields", "error"),
    [
        ({"kind": "bad"}, "invalid_kind"),
        ({"price": Decimal("0")}, "invalid_discount"),
        ({"old_price": Decimal("99.50")}, "invalid_discount"),
        ({"parts": (ProductComponent(id="part", quantity=1),)}, "simple_with_parts"),
        ({"kind": ProductKind.BUNDLE, "published": True}, "empty_bundle"),
        (
            {
                "kind": ProductKind.BUNDLE,
                "parts": (ProductComponent(id="product", quantity=1),),
            },
            "invalid_parts",
        ),
        (
            {
                "kind": ProductKind.BUNDLE,
                "parts": (
                    ProductComponent(id="part", quantity=1),
                    ProductComponent(id="part", quantity=2),
                ),
            },
            "duplicate_part",
        ),
        ({"published": True, "slug": "roll"}, "photo_or_archive"),
        ({"published": True, "photo_key": "roll.webp"}, "photo_or_archive"),
        (
            {
                "published": True,
                "slug": "roll",
                "photo_key": "roll.webp",
                "archived": True,
            },
            "photo_or_archive",
        ),
    ],
)
def test_product_rejects_invalid_catalog_state(product_factory, fields, error):
    with pytest.raises(RuleError, match=rf"^{error}$"):
        product_factory.build(**fields)


@pytest.mark.parametrize("quantity", [0, -1])
def test_recipe_requires_positive_portions(quantity):
    with pytest.raises(RuleError, match=r"^invalid_portions$"):
        ProductComponent(id="part", quantity=quantity)


def test_published_bundle_retains_recipe_order(product_factory):
    recipe = (
        ProductComponent(id="second-by-name", quantity=2),
        ProductComponent(id="first-by-name", quantity=1),
    )
    product = product_factory.build(
        kind=ProductKind.BUNDLE,
        photo_key="menu.webp",
        slug="set",
        published=True,
        parts=recipe,
    )
    assert product.parts == recipe
    assert product.price == Decimal("99.50")
