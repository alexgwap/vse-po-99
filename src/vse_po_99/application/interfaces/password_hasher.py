from typing import Protocol


class PasswordHasher(Protocol):
    """Hashes and verifies passwords off the event loop."""

    async def hash(self, password: str) -> str: ...

    async def verify(self, password: str, hash: str) -> bool: ...
