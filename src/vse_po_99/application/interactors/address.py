from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    AddressGateway,
    TransactionManager,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.address import (
        SaveAddressDto,
        SavedAddressDto,
    )
    from vse_po_99.domain.user import User


class ListAddressesInteractor:
    def __init__(self, gateway: AddressGateway) -> None:
        self._gateway = gateway

    async def __call__(self, user: User) -> list[SavedAddressDto]:
        return await self._gateway.addresses(user.id)


class SaveAddressInteractor:
    def __init__(self, gateway: AddressGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(self, dto: SaveAddressDto, user: User) -> list[SavedAddressDto]:
        user_id = user.id
        await self._gateway.save(user_id, dto)
        await self._trx.commit()
        return await self._gateway.addresses(user_id)


class DeleteAddressInteractor:
    def __init__(self, gateway: AddressGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(self, address_id: str, user: User) -> list[SavedAddressDto]:
        user_id = user.id
        await self._gateway.delete(user_id, address_id)
        await self._trx.commit()
        return await self._gateway.addresses(user_id)
