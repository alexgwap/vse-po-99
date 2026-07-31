from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductCreateDto:
    name: str
    price: int
    description: str | None = None
    is_active: bool = True


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductUpdateDto:
    name: str | None = None
    price: int | None = None
    description: str | None = None
    is_active: bool | None = None
