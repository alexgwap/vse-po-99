from typing import Protocol


class ImageConverter(Protocol):
    async def to_webp(self, data: bytes) -> bytes: ...
