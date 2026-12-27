from enum import StrEnum


class Role(StrEnum):
    CUSTOMER = "CUSTOMER"
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    CHEF = "CHEF"
    COURIER = "COURIER"

    @property
    def works(self) -> bool:
        return self != Role.CUSTOMER
