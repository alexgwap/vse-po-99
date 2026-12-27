from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.session import SessionDto


class SessionStore(Protocol):
    """Server-side session store, keyed by raw session id and spoken in DTOs."""

    async def create(self, user_id: str, email: str, user_agent: str) -> str: ...

    async def complete_login(
        self,
        user_id: str,
        email: str,
        user_agent: str,
        token: str,
        code: str,
        password_hash: str,
        access_version: int = 0,
    ) -> str: ...

    async def get(self, session_id: str) -> SessionDto | None: ...

    async def update(self, session_id: str) -> bool: ...

    async def delete(self, session_id: str) -> bool: ...

    async def delete_by_hash(self, session_hash: str) -> bool: ...

    async def delete_all(self, user_id: str) -> list[str]: ...

    async def delete_all_except(
        self, user_id: str, keep_session_id: str
    ) -> list[str]: ...

    async def get_active_sessions(self, user_id: str) -> list[SessionDto]: ...
