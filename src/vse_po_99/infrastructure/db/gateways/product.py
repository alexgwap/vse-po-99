from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,  # noqa: TC002 - Dishka reads this annotation
)

from vse_po_99.application.dto.product import (
    AvailabilityDto,
    ProductDetailsDto,
    ProductPageDto,
)
from vse_po_99.application.errors import found
from vse_po_99.application.interfaces import (
    ProductGateway,
    PublicUrlBuilder,  # noqa: TC001 - Dishka reads this annotation
)
from vse_po_99.domain.errors import RuleCode, RuleError, require
from vse_po_99.infrastructure.db.gateways.visibility import live, visible
from vse_po_99.infrastructure.db.mappers.product import ProductDBMapper
from vse_po_99.infrastructure.db.models.audit import AuditEntry
from vse_po_99.infrastructure.db.models.order import Order, OrderItem
from vse_po_99.infrastructure.db.models.product import (
    Product,
    ProductComponent,
)
from vse_po_99.infrastructure.db.models.restaurant import (
    Content,
    SectionProduct,
)

if TYPE_CHECKING:
    from vse_po_99.application.dto.product import (
        ProductCardDto,
        ProductSearchDto,
    )
    from vse_po_99.domain.product import Product as ProductEntity


class ProductDBGateway(ProductGateway):
    _mapper = ProductDBMapper()

    def __init__(self, session: AsyncSession, urls: PublicUrlBuilder) -> None:
        self._session = session
        self._urls = urls

    async def read_by_id(self, product_id: str) -> ProductEntity | None:
        obj = await self._session.get(Product, product_id)
        return (
            self._mapper.to_domain(obj, await self.parts(product_id)) if obj else None
        )

    async def lock(self, product_id: str) -> ProductEntity:
        await self._session.execute(select(func.pg_advisory_xact_lock(99002)))
        obj = found(
            await self._session.get(
                Product, product_id, with_for_update=True, populate_existing=True
            )
        )
        return self._mapper.to_domain(obj, await self.parts(product_id))

    async def save(self, product: ProductEntity) -> ProductCardDto:
        await self._session.execute(select(func.pg_advisory_xact_lock(99002)))
        obj = Product(id=product.id, owner_id=product.owner_id)
        return await self._write(product.owner_id, product, obj)

    async def update(self, author: str, product: ProductEntity) -> ProductCardDto:
        obj = found(await self._session.get(Product, product.id))
        return await self._write(author, product, obj)

    async def _write(
        self, author: str, product: ProductEntity, p: Product
    ) -> ProductCardDto:
        data = {
            k: v
            for k, v in asdict(product).items()
            if k
            not in (
                "id",
                "owner_id",
                "photo_key",
                "is_active",
                "parts",
                "published",
                "created_at",
                "updated_at",
            )
        }
        parts = product.parts
        publish = product.published
        if product.kind == "BUNDLE":
            require(
                not await self._session.scalar(
                    select(ProductComponent.bundle).where(
                        ProductComponent.component == p.id
                    )
                ),
                RuleCode.NESTED_BUNDLE,
            )
        ids = [part.id for part in parts]
        previous_parts = await self.parts(p.id)
        valid = await self._session.scalars(
            select(Product.id).where(
                Product.id.in_(ids),
                Product.id != p.id,
                Product.kind == "SIMPLE",
                or_(
                    ~Product.archived,
                    Product.id.in_([part["id"] for part in previous_parts]),
                ),
            )
        )
        require(len(valid.all()) == len(ids), RuleCode.INVALID_PARTS)
        before = {k: getattr(p, k) for k in data}
        before["published"] = bool(p.published_at)
        before["parts"] = previous_parts
        for k, value in data.items():
            setattr(p, k, value)
        p.published_at = (p.published_at or datetime.now(UTC)) if publish else None
        if p in self._session:
            p.updated_at = datetime.now(UTC)
        self._session.add(p)
        await self._session.flush()
        await self._session.execute(
            delete(ProductComponent).where(ProductComponent.bundle == p.id)
        )
        for i, item in enumerate(parts):
            self._session.add(
                ProductComponent(
                    bundle=p.id,
                    component=item.id,
                    position=i,
                    quantity=item.quantity,
                )
            )
        self._session.add(
            AuditEntry(
                author=author,
                target="product/" + p.id,
                change={
                    "before": before,
                    "after": data,
                    "parts": [asdict(part) for part in parts],
                    "published": publish,
                },
            )
        )
        return self._mapper.to_card(p, self._urls)

    async def details(self, product_id: str, internal: bool) -> ProductDetailsDto:
        try:
            uid = str(UUID(product_id))
        except ValueError:
            uid = None
        stmt = select(Product)
        if not internal:
            stmt = stmt.where(visible())
        if uid is None:
            stmt = stmt.where(Product.slug == product_id)
        elif internal:
            stmt = stmt.where(Product.id == uid)
        else:
            stmt = (
                stmt.where(or_(Product.id == uid, Product.slug == product_id))
                .order_by((Product.id == uid).desc())
                .limit(1)
            )
        obj = found(await self._session.scalar(stmt))
        card = self._mapper.to_card(obj, self._urls)
        return ProductDetailsDto(**asdict(card), parts=await self.parts(obj.id))

    async def set_availability(
        self, author: str, product_id: str, available: bool
    ) -> AvailabilityDto:
        p = await self._session.get(Product, product_id, with_for_update=True)
        if p is None:
            raise RuleError(RuleCode.NOT_FOUND)
        self._session.add(
            AuditEntry(
                author=author,
                target="product/" + product_id,
                change={"available": [p.is_active, available]},
            )
        )
        p.is_active = available
        related = await self._session.execute(
            select(Product.id, Product.name)
            .join(ProductComponent, ProductComponent.bundle == Product.id)
            .where(ProductComponent.component == product_id)
        )
        return AvailabilityDto(
            available=available, bundles=[dict(row) for row in related.mappings()]
        )

    async def search(self, filters: ProductSearchDto, internal: bool) -> ProductPageDto:
        stmt = select(Product)
        if not internal:
            stmt = stmt.where(visible())
        if filters.q:
            stmt = stmt.where(
                or_(
                    *(
                        col.icontains(filters.q, autoescape=True)
                        for col in (
                            Product.name,
                            Product.description,
                            Product.ingredients,
                        )
                    )
                )
            )
        for k, col in [
            ("available", Product.is_active),
            ("new", Product.new),
            ("spicy", Product.spicy),
            ("discount", Product.old_price.is_not(None)),
        ]:
            if (value := getattr(filters, k)) is not None:
                stmt = stmt.where(col == value)
        if filters.minimum is not None:
            stmt = stmt.where(Product.price >= filters.minimum)
        if filters.maximum is not None:
            stmt = stmt.where(Product.price <= filters.maximum)
        rank = (
            select(func.min(SectionProduct.position))
            .join(Content)
            .where(SectionProduct.product == Product.id)
        )
        if filters.sections:
            rank = rank.where(SectionProduct.section.in_(filters.sections))
        if not internal:
            rank = rank.where(live())
        sold = (
            select(func.sum(OrderItem.quantity))
            .join(Order)
            .where(
                OrderItem.product == Product.id,
                Order.completed >= func.now() - timedelta(days=30),
            )
        )
        order = {
            "price": Product.price,
            "price_desc": Product.price.desc(),
            "fresh": Product.published_at.desc(),
            "created": Product.created_at.desc(),
            "updated": Product.updated_at.desc(),
            "discount": (
                (Product.old_price - Product.price) / func.nullif(Product.old_price, 0)
            ).desc(),
            "weight": Product.weight_g.desc(),
            "popular": sold.scalar_subquery().desc(),
            "manual": rank.scalar_subquery(),
        }
        if filters.sections:
            stmt = stmt.where(rank.scalar_subquery().is_not(None))
        total = await self._session.scalar(
            select(func.count()).select_from(stmt.subquery())
        )
        offset, limit = filters.offset, filters.limit
        by_time = filters.sort in {"created", "updated"}
        primary = order[filters.sort] if by_time else order[filters.sort].nulls_last()
        rows = await self._session.scalars(
            stmt.order_by(primary, Product.id.desc() if by_time else Product.id)
            .offset(offset)
            .limit(limit)
        )
        return ProductPageDto(
            total=total or 0,
            items=[self._mapper.to_card(p, self._urls) for p in rows],
            next=offset + limit if total and offset + limit < total else None,
        )

    async def parts(self, product_id: str) -> list[dict]:
        return (await self.parts_by_bundle([product_id])).get(product_id, [])

    async def parts_by_bundle(self, bundle_ids: list[str]) -> dict[str, list[dict]]:
        if not bundle_ids:
            return {}
        rows = await self._session.execute(
            select(
                ProductComponent.bundle,
                Product.id,
                Product.name,
                ProductComponent.quantity,
            )
            .join(ProductComponent, ProductComponent.component == Product.id)
            .where(ProductComponent.bundle.in_(bundle_ids))
            .order_by(ProductComponent.bundle, ProductComponent.position)
        )
        groups: dict[str, list[dict]] = {}
        for bundle, product, name, quantity in rows:
            groups.setdefault(bundle, []).append(
                {"id": product, "name": name, "quantity": quantity}
            )
        return groups

    async def replace_photo(
        self, author: str, kind: str, product_id: str, key: str
    ) -> None:
        p = (
            await self._session.get(Product, product_id, with_for_update=True)
            if kind == "product"
            else await self._session.get(Content, product_id, with_for_update=True)
        )
        if p is None:
            raise RuleError(RuleCode.NOT_FOUND)
        # Task retries and delayed uploads may arrive after a newer replacement.
        if p.photo_key and p.photo_key.startswith("menu/") and p.photo_key >= key:
            return
        self._session.add(
            AuditEntry(
                author=author,
                target=kind + "/" + product_id,
                change={"photo": [p.photo_key, key]},
            )
        )
        p.photo_key = key

    async def read_by_owner(self, owner_id: str) -> list[ProductEntity]:
        rows = (
            await self._session.scalars(
                select(Product).where(Product.owner_id == owner_id)
            )
        ).all()
        parts = await self.parts_by_bundle([row.id for row in rows])
        return [self._mapper.to_domain(row, parts.get(row.id, [])) for row in rows]
