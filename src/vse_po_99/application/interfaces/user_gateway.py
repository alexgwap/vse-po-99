from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.user import UserCreateDto, UserUpdateDto
    from vse_po_99.domain.user import User


class UserReader(Protocol):
    async def read_by_id(self, user_id: str) -> User | None: ...

    async def read_by_email(self, email: str) -> User | None: ...

    async def read_many(self, limit: int = 10, offset: int = 0) -> list[User]: ...


class UserSaver(Protocol):
    async def create(
        self,
        user_id: str,
        dto: UserCreateDto,
    ) -> User | None: ...


class UserUpdater(Protocol):
    async def update(self, user_id: str, dto: UserUpdateDto) -> User | None: ...


class UserDeleter(Protocol):
    """Erase account data while retaining references to the user in business history."""

    async def delete(self, user_id: str) -> None: ...


class UserGateway(UserReader, UserSaver, UserUpdater, UserDeleter, Protocol): ...


class CredentialReader(Protocol):
    async def lock_user(self, user_id: str) -> User | None: ...
