from pydantic import BaseModel


class ProductCacheSchema(BaseModel):
    id: str
    owner_id: str
    name: str
    price: int
    photo_key: str | None
