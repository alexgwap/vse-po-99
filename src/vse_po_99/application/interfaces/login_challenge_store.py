from typing import Protocol


class LoginChallengeStore(Protocol):
    """The pending email-code challenge for an account."""

    async def create(
        self, user_id: str, email: str, password_hash: str
    ) -> tuple[str, str]: ...

    async def get_email(self, token: str) -> str | None: ...

    async def invalidate(self, user_id: str) -> None: ...
