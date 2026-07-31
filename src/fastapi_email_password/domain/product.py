from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class Product:
    id: str
    owner_id: str
    name: str
    price: int
    description: str | None = None
    photo_key: str | None = None
    is_active: bool = True
