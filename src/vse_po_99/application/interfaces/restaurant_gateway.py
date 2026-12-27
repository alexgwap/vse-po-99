from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.restaurant import ContentDto, SaveContentDto
    from vse_po_99.domain.restaurant import RestaurantSettings


class RestaurantGateway(Protocol):
    async def conditions(self) -> RestaurantSettings: ...
    async def configure(self, author: str, settings: RestaurantSettings) -> None: ...
    async def content(
        self, internal: bool, *, slug: str | None = None, kinds: tuple[str, ...] = ()
    ) -> list[ContentDto]: ...
    async def save_content(self, author: str, dto: SaveContentDto) -> ContentDto: ...
