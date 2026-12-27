from typing import Protocol


class EmailVerificationTokenStore(Protocol):
    """One-time tokens embedded in the address-confirmation link.

    Deliberately standalone rather than inheriting a shared base: each token
    purpose owns its own contract, free to diverge (extra args, different
    return shapes) without dragging the others along.
    """

    async def create(self, user_id: str) -> str: ...

    async def peek(self, token: str) -> str | None: ...

    async def consume(self, token: str) -> str | None: ...

    async def invalidate(self, user_id: str) -> None: ...
