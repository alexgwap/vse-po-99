from typing import Protocol


class TwoFactorCodes(Protocol):
    """Issues and verifies short-lived, attempt-limited 2FA codes per user."""

    async def create_code(self, user_id: str) -> str: ...

    async def verify_code(self, raw_code: str, user_id: str) -> bool: ...
