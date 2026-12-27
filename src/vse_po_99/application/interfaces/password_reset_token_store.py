from typing import Protocol


class PasswordResetTokenStore(Protocol):
    """One-time tokens embedded in the password-reset link.

    Deliberately standalone rather than inheriting a shared base: each token
    purpose owns its own contract, free to diverge (extra args, different
    return shapes) without dragging the others along.
    """

    async def create_if_allowed(self, user_id: str) -> str | None: ...

    async def peek(self, token: str) -> str | None: ...

    async def consume(self, token: str) -> str | None: ...

    async def invalidate(self, user_id: str) -> None: ...
