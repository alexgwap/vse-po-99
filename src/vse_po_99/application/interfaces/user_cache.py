from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.domain.user import User


class UserCacheReader(Protocol):
    async def generation(self, user_id: str) -> str | None: ...

    async def get(self, user_id: str, generation: str) -> User | None: ...

    async def set(self, user: User, generation: str) -> None: ...


class UserCacheInvalidator(Protocol):
    async def delete(self, user_id: str) -> None:
        """Evict the cached user.

        Best-effort: never raises. A failed delete is bounded staleness (until
        TTL), not a failed request, so callers invalidate after commit without
        wrapping.
        """
        ...


class UserCache(UserCacheReader, UserCacheInvalidator, Protocol): ...
