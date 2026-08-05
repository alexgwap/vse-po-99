from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from fastapi_email_password.domain.user import User


class UserCacheReader(Protocol):
    async def get(self, user_id: str) -> User | None: ...

    async def set(self, user: User) -> None: ...


class UserCacheInvalidator(Protocol):
    async def delete(self, user_id: str) -> None:
        """Evict the cached user.

        Best-effort: never raises. A failed delete is bounded staleness (until
        TTL), not a failed request, so callers invalidate after commit without
        wrapping.
        """
        ...


class UserCache(UserCacheReader, UserCacheInvalidator, Protocol): ...
