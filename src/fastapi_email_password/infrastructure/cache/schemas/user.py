from pydantic import BaseModel


class UserCacheSchema(BaseModel):
    id: str
    email: str
    password_hash: str
    first_name: str
    last_name: str
    is_verified: bool
    photo_key: str | None
