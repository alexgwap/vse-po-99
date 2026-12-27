from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from vse_po_99.application.dto.restaurant import (
    HomeDto,
)
from vse_po_99.application.errors import found
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    RestaurantGateway,
    TransactionManager,
)
from vse_po_99.domain.errors import RuleCode, require

if TYPE_CHECKING:
    from vse_po_99.application.dto.restaurant import (
        ContentDto,
        RestaurantSettingsDto,
        SaveContentDto,
    )
    from vse_po_99.domain.restaurant import RestaurantSettings
    from vse_po_99.domain.user import User


class GetHomeInteractor:
    def __init__(self, gateway: RestaurantGateway) -> None:
        self._gateway = gateway

    async def __call__(self, user: User | None = None) -> HomeDto:
        if user:
            user.require_admin()
        rules = await self._gateway.conditions()
        return HomeDto(
            conditions=rules,
            callback=rules.callback(datetime.now(UTC)),
            content=await self._gateway.content(user is not None),
        )


class UpdateRestaurantSettingsInteractor:
    def __init__(self, gateway: RestaurantGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(
        self, dto: RestaurantSettingsDto, user: User, *, preview: bool = False
    ) -> RestaurantSettings:
        author = user.require_admin()
        settings = dto.to_domain()
        if not preview:
            await self._gateway.configure(author, settings)
            await self._trx.commit()
        return settings


class GetPublicContentInteractor:
    def __init__(self, gateway: RestaurantGateway) -> None:
        self._gateway = gateway

    async def __call__(self, slug: str, *, page: bool) -> ContentDto:
        kinds = ("page",) if page else ("category", "collection")
        blocks = await self._gateway.content(False, slug=slug, kinds=kinds)
        return found(next(iter(blocks), None))


class SaveContentInteractor:
    def __init__(self, gateway: RestaurantGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(self, dto: SaveContentDto, user: User) -> ContentDto:
        author = user.require_admin()
        require(len(set(dto.products)) == len(dto.products), RuleCode.DUPLICATE_PRODUCT)
        require(
            not dto.starts or not dto.ends or dto.starts < dto.ends,
            RuleCode.INVALID_PERIOD,
        )
        result = await self._gateway.save_content(author, dto)
        await self._trx.commit()
        return result
