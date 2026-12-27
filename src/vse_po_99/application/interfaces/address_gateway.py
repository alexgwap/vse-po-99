from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from vse_po_99.application.dto.address import (
        AddressDto,
        SaveAddressDto,
        SavedAddressDto,
    )


class AddressGateway(Protocol):
    async def read(self, user_id: str, address_id: str) -> AddressDto: ...

    async def addresses(self, user_id: str) -> list[SavedAddressDto]: ...

    async def save(self, user_id: str, dto: SaveAddressDto) -> None: ...

    async def delete(self, user_id: str, address_id: str) -> None: ...
