import asyncio
from io import BytesIO

from PIL import Image


class PillowImageConverter:
    def __init__(self, quality: int) -> None:
        self._quality = quality
        self._slots = asyncio.Semaphore(2)

    async def to_webp(self, data: bytes) -> bytes:
        async with self._slots:
            try:
                return await asyncio.to_thread(self._convert, data)
            except Image.DecompressionBombError as exc:
                raise ValueError("invalid dimensions") from exc

    def _convert(self, data: bytes) -> bytes:
        with Image.open(BytesIO(data), formats=("PNG", "WEBP", "JPEG")) as img:
            if max(img.size) > 8192 or img.width * img.height > 12000000:
                raise ValueError("invalid dimensions")
            img.load()
            has_alpha = img.mode in ("RGBA", "LA") or (
                img.mode == "P" and "transparency" in img.info
            )
            converted = img.convert("RGBA" if has_alpha else "RGB")
            out = BytesIO()
            converted.save(out, format="WEBP", quality=self._quality, method=6)
            return out.getvalue()
