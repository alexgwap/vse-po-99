from __future__ import annotations

from dataclasses import asdict, replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid7

from sqlalchemy import case, delete, func, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.restaurant import (
    ContentDto,
    RestaurantSettingsDto,
)
from vse_po_99.application.errors import found
from vse_po_99.application.interfaces import (
    PublicUrlBuilder,  # noqa: TC001 - Dishka reads this annotation
    RestaurantGateway,
)
from vse_po_99.config.restaurant import default_restaurant_settings
from vse_po_99.infrastructure.db.gateways.visibility import live, visible
from vse_po_99.infrastructure.db.mappers.common import fields
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.product import Product
from vse_po_99.infrastructure.db.models.restaurant import (
    Content,
    Restaurant,
    SectionProduct,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.restaurant import (
        SaveContentDto,
    )
    from vse_po_99.domain.restaurant import RestaurantSettings

_SETTINGS_LOCK = 99003


class RestaurantDBGateway(RestaurantGateway):
    def __init__(self, session: AsyncSession, urls: PublicUrlBuilder) -> None:
        self._session = session
        self._urls = urls

    async def conditions(self) -> RestaurantSettings:
        row = await self._session.get(Restaurant, 1)
        return (
            RestaurantSettingsDto.from_json(row.data).to_domain()
            if row
            else default_restaurant_settings()
        )

    async def lock_conditions_for_read(self) -> None:
        await self._session.execute(
            select(func.pg_advisory_xact_lock_shared(_SETTINGS_LOCK))
        )

    async def configure(self, author: str, settings: RestaurantSettings) -> None:
        data = asdict(settings)
        await self._session.execute(select(func.pg_advisory_xact_lock(_SETTINGS_LOCK)))
        old = await self.conditions()
        self._session.add(
            AuditEntry(
                author=author,
                target="restaurant",
                change={"before": asdict(old), "after": data},
            )
        )
        await self._session.merge(Restaurant(id=1, data=data))

    async def content(
        self, internal: bool, *, slug: str | None = None, kinds: tuple[str, ...] = ()
    ) -> list[ContentDto]:
        stmt = select(Content).order_by(Content.position, Content.id)
        if not internal:
            stmt = stmt.where(live())
        if slug is not None:
            stmt = stmt.where(Content.slug == slug)
        if kinds:
            stmt = stmt.where(Content.kind.in_(kinds))
        rows = (await self._session.scalars(stmt)).all()
        if not rows:
            return []
        groups: dict[str, list[str]] = {row.id: [] for row in rows}
        items = (
            select(SectionProduct.section, SectionProduct.product)
            .join(Product, Product.id == SectionProduct.product)
            .where(SectionProduct.section.in_(groups.keys()))
            .order_by(SectionProduct.position)
        )
        if not internal:
            items = items.where(visible())
        for section, product_id in await self._session.execute(items):
            groups[section].append(product_id)
        cards = [self.card_content(obj, groups[obj.id]) for obj in rows]
        if internal:
            return cards
        targets = {card.target for card in cards if card.target}
        live_targets = await self._live_targets(targets)
        return [
            replace(card, target=None)
            if card.target and card.target not in live_targets
            else card
            for card in cards
        ]

    async def _live_targets(self, targets: set[str]) -> set[str]:
        if not targets:
            return set()
        product_slugs = {
            target.removeprefix("/products/")
            for target in targets
            if target.startswith("/products/")
        }
        content_slugs = {
            target.rsplit("/", 1)[-1]
            for target in targets
            if target.startswith(("/pages/", "/sections/"))
        }
        sections = select(
            func.concat(
                case((Content.kind == "page", "/pages/"), else_="/sections/"),
                Content.slug,
            )
        ).where(
            live(),
            Content.slug.in_(content_slugs),
            Content.kind.in_(("category", "collection", "page")),
        )
        products = select(func.concat("/products/", Product.slug)).where(
            visible(), Product.slug.in_(product_slugs)
        )
        return set(await self._session.scalars(sections.union_all(products)))

    def card_content(self, obj: Content, products: list[str]) -> ContentDto:
        data = fields(obj)
        key = data.pop("photo_key")
        data["photo"] = self._urls.public_url(key) if key else None
        return ContentDto(**data, products=products)

    async def save_content(self, author: str, dto: SaveContentDto) -> ContentDto:
        data = asdict(dto)
        content_id = data.pop("id")
        products = data.pop("products")
        for field in ("starts", "ends"):
            if data[field] is not None:
                data[field] = data[field].astimezone(UTC)
        obj = (
            await self._session.get(Content, content_id, with_for_update=True)
            if content_id
            else Content(id=str(uuid7()))
        )
        obj = found(obj)
        before: dict = {k: str(getattr(obj, k)) for k in data}
        before["products"] = list(
            await self._session.scalars(
                select(SectionProduct.product)
                .where(SectionProduct.section == obj.id)
                .order_by(SectionProduct.position)
            )
        )
        for k, v in data.items():
            setattr(obj, k, v)
        if content_id:
            obj.updated_at = datetime.now(UTC)
        self._session.add(obj)
        await self._session.flush()
        await self._session.execute(
            delete(SectionProduct).where(SectionProduct.section == obj.id)
        )
        self._session.add_all(
            [
                SectionProduct(section=obj.id, product=product_id, position=i)
                for i, product_id in enumerate(products)
            ]
        )
        self._session.add(
            AuditEntry(
                author=author,
                target="content/" + obj.id,
                change={
                    "before": before,
                    "after": {k: str(v) for k, v in data.items()}
                    | {"products": products},
                },
            )
        )
        return self.card_content(obj, products)
