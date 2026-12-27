from decimal import Decimal

from vse_po_99.domain.restaurant import PaymentMethod, RestaurantSettings


def default_restaurant_settings() -> RestaurantSettings:
    return RestaurantSettings(
        name="Всё по 99",
        phone="+7 (3452) 57-99-15",
        address="Тюмень, Пермякова, 7Б, ТЦ «Матрикс», 3 этаж",
        hours=[["10:00", "23:00" if day in (4, 5) else "22:00"] for day in range(7)],
        tariffs={"8": Decimal(200), "10": Decimal(250)},
        minimum=Decimal(700),
        pickup_minimum=Decimal(0),
        payments=[PaymentMethod.CASH, PaymentMethod.TERMINAL, PaymentMethod.TRANSFER],
        horizon=7,
    )
