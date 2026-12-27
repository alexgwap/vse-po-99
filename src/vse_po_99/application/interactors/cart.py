from __future__ import annotations

from typing import TYPE_CHECKING

from vse_po_99.application.interactors.auth import (
    AuthenticateInteractor,  # noqa: TC001 - Dishka reads this annotation
)
from vse_po_99.application.interfaces import (  # noqa: TC001 - Dishka resolves these at runtime.
    CartGateway,
    OrderReader,
    TransactionManager,
)
from vse_po_99.domain.errors import RuleCode, RuleError

if TYPE_CHECKING:
    from vse_po_99.application.dto.cart import (
        CartDto,
        CartItemDto,
        FavoriteDto,
        FavoritesDto,
        RepeatOrderDto,
    )
    from vse_po_99.domain.user import User


class MergeCartInteractor:
    def __init__(
        self,
        gateway: CartGateway,
        trx: TransactionManager,
        auth: AuthenticateInteractor,
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._auth = auth

    async def __call__(self, signed: str, guest_cart_id: str | None) -> None:
        session = await self._auth(signed)
        if not session:
            raise RuleError(RuleCode.INACTIVE_SESSION)
        if guest_cart_id is not None:
            await self._gateway.merge(session.user_id, guest_cart_id)
        await self._trx.commit()


class GetCartInteractor:
    def __init__(self, gateway: CartGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(self, user: User | None, guest_cart_id: str) -> CartDto:
        owner = await self._gateway.merge(user.id if user else None, guest_cart_id)
        result = await self._gateway.cart(owner)
        await self._trx.commit()
        return result


class SetCartItemInteractor:
    def __init__(self, gateway: CartGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(
        self, dto: CartItemDto, user: User | None, guest_cart_id: str
    ) -> CartDto:
        owner = await self._gateway.merge(user.id if user else None, guest_cart_id)
        await self._gateway.set_item(owner, dto.id, dto.quantity, False)
        result = await self._gateway.cart(owner)
        await self._trx.commit()
        return result


class GetFavoritesInteractor:
    def __init__(self, gateway: CartGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(self, user: User | None, guest_cart_id: str) -> FavoritesDto:
        owner = await self._gateway.merge(user.id if user else None, guest_cart_id)
        result = await self._gateway.favorites(owner)
        await self._trx.commit()
        return result


class SetFavoriteInteractor:
    def __init__(self, gateway: CartGateway, trx: TransactionManager) -> None:
        self._gateway = gateway
        self._trx = trx

    async def __call__(
        self, dto: FavoriteDto, user: User | None, guest_cart_id: str
    ) -> FavoritesDto:
        owner = await self._gateway.merge(user.id if user else None, guest_cart_id)
        await self._gateway.set_item(owner, dto.id, int(dto.add), True)
        result = await self._gateway.favorites(owner)
        await self._trx.commit()
        return result


class RepeatOrderInteractor:
    def __init__(
        self, gateway: CartGateway, trx: TransactionManager, orders: OrderReader
    ) -> None:
        self._gateway = gateway
        self._trx = trx
        self._orders = orders

    async def __call__(
        self, order_id: str, user: User, guest_cart_id: str | None = None
    ) -> RepeatOrderDto:
        original = await self._orders.view(order_id, user, guest_cart_id=guest_cart_id)
        owner = await self._gateway.merge(user.id, guest_cart_id)
        result = await self._gateway.repeat(owner, original.items)
        await self._trx.commit()
        return result
