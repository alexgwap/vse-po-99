from fastapi_email_password.domain.user import User as UserEntity
from fastapi_email_password.infrastructure.db.models.user import User


class UserDBMapper:
    def to_domain(self, obj: User) -> UserEntity:
        return UserEntity(
            id=obj.id,
            email=obj.email,
            first_name=obj.first_name,
            last_name=obj.last_name,
            is_verified=obj.is_verified,
            password_hash=obj.password_hash,
            photo_key=obj.photo_key,
        )
