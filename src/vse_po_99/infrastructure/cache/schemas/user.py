from datetime import datetime

from pydantic import BaseModel

from vse_po_99.domain.access import Role


class UserCacheSchema(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    is_verified: bool
    phone: str | None
    role: Role
    blocked: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
