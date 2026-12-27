from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class AddressDto:
    city: str
    street: str
    house: str
    apartment: str | None = None
    entrance: str | None = None
    floor: str | None = None
    intercom: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class SaveAddressDto(AddressDto):
    preferred: bool = False
    id: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class SavedAddressDto:
    id: str
    data: AddressDto
    preferred: bool
