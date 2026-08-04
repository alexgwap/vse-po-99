import asyncio
from io import BytesIO

from PIL import Image


class PillowImageConverter:
    def __init__(self, quality: int) -> None:
        self._quality = quality

    async def to_webp(self, data: bytes) -> bytes:
        return await asyncio.to_thread(self._convert, data)

    def _convert(self, data: bytes) -> bytes:
        with Image.open(BytesIO(data)) as img:
            img.load()
            has_alpha = img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            )
            img = img.convert("RGBA" if has_alpha else "RGB")
            out = BytesIO()
            img.save(out, format="WEBP", quality=self._quality, method=6)
            return out.getvalue()
