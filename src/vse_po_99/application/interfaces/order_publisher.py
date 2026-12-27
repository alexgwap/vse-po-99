from typing import Protocol


class OrderPublisher(Protocol):
    async def after_commit(self, oid: str) -> None: ...
