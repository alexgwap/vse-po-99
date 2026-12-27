from decimal import Decimal
from uuid import uuid4

from polyfactory import Use
from polyfactory.factories import DataclassFactory
from polyfactory.pytest_plugin import register_fixture

from vse_po_99.config.restaurant import default_restaurant_settings
from vse_po_99.domain.order import FulfillmentMethod, Order
from vse_po_99.domain.product import Product
from vse_po_99.domain.restaurant import PaymentMethod
from vse_po_99.domain.user import User


@register_fixture
class OrderFactory(DataclassFactory[Order]):
    __use_defaults__ = True

    id = "unit-order"
    version = 1
    settings = Use(default_restaurant_settings)
    method = FulfillmentMethod.DELIVERY
    subtotal = Decimal("798.00")
    payment = PaymentMethod.TERMINAL
    cash = None


@register_fixture
class UserFactory(DataclassFactory[User]):
    __use_defaults__ = True

    id = "unit-user"
    email = "test@example.org"
    first_name = "Test"
    last_name = "User"
    is_verified = True
    password_hash = Use(lambda: uuid4().hex)


@register_fixture
class ProductFactory(DataclassFactory[Product]):
    __use_defaults__ = True

    id = "product"
    owner_id = "owner"
    name = "Test product"
    price = Decimal("99.50")
