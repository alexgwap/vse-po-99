from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING
from uuid import uuid7

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.address import (
    AddressDto,
    SavedAddressDto,
)
from vse_po_99.application.errors import found
from vse_po_99.application.interfaces import (
    AddressGateway,
)
from vse_po_99.domain.errors import RuleCode, require
from vse_po_99.infrastructure.db.gateways.user_locks import lock_existing_account
from vse_po_99.infrastructure.db.models.address import Address

if TYPE_CHECKING:
    from vse_po_99.application.dto.address import (
        SaveAddressDto,
    )


class AddressDBGateway(AddressGateway):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def read(self, user_id: str, address_id: str) -> AddressDto:
        obj = found(await self._session.get(Address, address_id))
        require(obj.customer == user_id, RuleCode.ADDRESS_NOT_FOUND)
        return AddressDto(**obj.data)

    async def _lock_addresses(self, user_id: str) -> None:
        await lock_existing_account(self._session, user_id)
        await self._session.execute(
            select(func.pg_advisory_xact_lock(99004, func.hashtext(user_id)))
        )

    async def save(self, user_id: str, dto: SaveAddressDto) -> None:
        await self._lock_addresses(user_id)
        obj = (
            found(await self._session.get(Address, dto.id, with_for_update=True))
            if dto.id
            else Address(id=str(uuid7()), customer=user_id)
        )
        require(obj.customer == user_id, RuleCode.NOT_FOUND)
        if dto.preferred:
            await self._session.execute(
                update(Address)
                .where(Address.customer == user_id)
                .values(preferred=False)
            )
        data = {k: v for k, v in asdict(dto).items() if k not in ("id", "preferred")}
        obj.preferred = dto.preferred
        obj.data = data
        self._session.add(obj)

    async def delete(self, user_id: str, address_id: str) -> None:
        await self._lock_addresses(user_id)
        obj = found(await self._session.get(Address, address_id, with_for_update=True))
        require(obj.customer == user_id, RuleCode.NOT_FOUND)
        await self._session.delete(obj)

    async def addresses(self, user_id: str) -> list[SavedAddressDto]:
        stmt = select(Address).where(Address.customer == user_id)
        return [
            SavedAddressDto(id=a.id, data=AddressDto(**a.data), preferred=a.preferred)
            for a in await self._session.scalars(
                stmt.order_by(Address.preferred.desc(), Address.id)
            )
        ]
