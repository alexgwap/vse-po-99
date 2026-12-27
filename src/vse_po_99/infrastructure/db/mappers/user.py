from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.domain.access import Role
from vse_po_99.domain.user import User as UserEntity

if TYPE_CHECKING:
    from vse_po_99.infrastructure.db.models.user import User


class UserDBMapper:
    def to_domain(self, obj: User) -> UserEntity:
        return UserEntity(
            id=obj.id,
            email=obj.email,
            first_name=obj.first_name,
            last_name=obj.last_name,
            is_verified=obj.is_verified,
            blocked=obj.blocked,
            access_version=obj.access_version,
            retained_session_id=obj.retained_session_id,
            password_hash=obj.password_hash,
            phone=obj.phone,
            role=Role(obj.role),
            created_at=obj.created_at,
            updated_at=obj.updated_at,
            deleted_at=obj.deleted_at,
        )
