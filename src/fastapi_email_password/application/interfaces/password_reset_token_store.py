from typing import Protocol


class PasswordResetTokenStore(Protocol):
    """One-time tokens embedded in the password-reset link.

    Deliberately standalone rather than inheriting a shared base: each token
    purpose owns its own contract, free to diverge (extra args, different
    return shapes) without dragging the others along.
    """

    async def create(self, user_id: str) -> str: ...

    async def peek(self, token: str) -> str | None: ...

    async def consume(self, token: str) -> str | None: ...
