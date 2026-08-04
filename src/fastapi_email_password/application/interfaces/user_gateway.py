from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.application.dto.user import UserUpdateDto
    from fastapi_email_password.domain.user import User


class UserReader(Protocol):
    async def read_by_id(self, user_id: str) -> User | None: ...

    async def read_by_email(self, email: str) -> User | None: ...

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[User]: ...


class UserSaver(Protocol):
    async def create(
        self,
        user_id: str,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str,
    ) -> User | None: ...


class UserUpdater(Protocol):
    async def update(self, user_id: str, dto: UserUpdateDto) -> User | None: ...

    async def set_photo_key(self, user_id: str, key: str | None) -> None: ...


class UserDeleter(Protocol):
    async def delete(self, user_id: str) -> None: ...


class UserGateway(UserReader, UserSaver, UserUpdater, UserDeleter, Protocol): ...
