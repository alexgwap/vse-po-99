import uuid

from pydantic import BaseModel


class User(BaseModel):
    id: uuid.UUID
    is_verified: bool
    email: str
    password_hash: str
