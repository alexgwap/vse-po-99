from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.domain.user import User


class UserCache(Protocol):
    async def get(self, user_id: str) -> User | None: ...

    async def set(self, user: User) -> None: ...

    async def delete(self, user_id: str) -> None: ...
