from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.account import (
        AccountDto,
        AccountProfileUpdateDto,
        PreferencesDto,
    )
    from vse_po_99.domain.access import Role
    from vse_po_99.domain.user import User


class AccountGateway(Protocol):
    async def preferences(
        self, user_id: str, data: PreferencesDto | None
    ) -> PreferencesDto | None: ...

    async def credential(self, user_id: str) -> str: ...

    async def email(self, user_id: str, email: str) -> None: ...

    async def active_user(self, user_id: str) -> User: ...

    async def directory(self, offset: int) -> list[AccountDto]: ...

    async def update_profile(
        self, author: str, user_id: str, data: AccountProfileUpdateDto
    ) -> tuple[AccountDto, bool]: ...

    async def change(
        self, author: str, user_id: str, role: Role, blocked: bool, reason: str
    ) -> None: ...
