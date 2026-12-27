from typing import Protocol


class TaskManager(Protocol):
    """Enqueues background jobs (emails, image processing) onto the worker."""

    async def send_2fa(
        self, email: str, code: str, *, email_change: bool = False
    ) -> None: ...

    async def send_confirmation(self, email: str, token: str) -> None: ...

    async def send_password_reset(self, email: str, token: str) -> None: ...

    async def process_photo(
        self, key: str, kind: str, resource_id: str, author: str
    ) -> None: ...
