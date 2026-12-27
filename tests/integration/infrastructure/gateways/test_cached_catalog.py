from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import update

from tests.support.orders import LocalMenuURLs
from vse_po_99.application.dto.product import ProductSearchDto
from vse_po_99.config.cache import CacheConfig
from vse_po_99.infrastructure.cache.product import RedisProductCache
from vse_po_99.infrastructure.db.gateways.product import ProductDBGateway
from vse_po_99.infrastructure.db.models.product import Product
from vse_po_99.infrastructure.gateways.cached_catalog import (
    CachedCatalogGateway,
    CatalogReadLocks,
)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.postgres,
    pytest.mark.redis,
    pytest.mark.asyncio,
]


async def test_catalog_cache_generation_and_public_private_separation(
    pg_shop, redis_client
):
    config = CacheConfig(base_prefix=uuid4().hex)
    filters = ProductSearchDto(minimum=Decimal("99.50"))
    locks = CatalogReadLocks()

    def catalog(db):
        return CachedCatalogGateway(
            ProductDBGateway(db, LocalMenuURLs()), redis_client, config, locks
        )

    async with pg_shop.sessions() as db:
        initial = await catalog(db).search(filters, False)
        assert initial.total == 3
        assert (await catalog(db).details(pg_shop.pickup, False)).price == Decimal(
            "99.50"
        )

    async with pg_shop.sessions() as db:
        await db.execute(
            update(Product)
            .where(Product.id == pg_shop.pickup)
            .values(price=Decimal("98.50"), published_at=None)
        )
        await db.commit()

    async with pg_shop.sessions() as db:
        reader = catalog(db)
        equivalent = replace(filters, minimum=Decimal("99.5"))
        assert (await reader.search(equivalent, False)).total == initial.total
        assert (await reader.details(pg_shop.pickup, True)).price == Decimal("98.50")
        assert (await reader.search(filters, True)).total == 2

    await RedisProductCache(redis_client, config).delete(pg_shop.pickup)
    async with pg_shop.sessions() as db:
        assert (await catalog(db).search(filters, False)).total == 2
        from vse_po_99.domain.errors import RuleError

        with pytest.raises(RuleError, match=r"^not_found$"):
            await catalog(db).details(pg_shop.pickup, False)


@pytest.mark.parametrize("lookup", ["details", "search"])
async def test_catalog_returns_sql_result_when_redis_rejects_cache_fill(
    pg_shop, redis_client, lookup
):
    from redis.asyncio import Redis

    prefix = uuid4().hex
    config = CacheConfig(base_prefix=prefix)
    account = f"reader-{prefix}"
    await redis_client.acl_setuser(
        account,
        enabled=True,
        nopass=True,
        keys=[f"{prefix}:*"],
        commands=["+get", "+ping"],
    )
    try:
        # Redis accepts generation and cache reads, but declines SET.
        async with Redis(
            unix_socket_path=redis_client.connection_pool.connection_kwargs["path"],
            username=account,
            decode_responses=True,
        ) as limited:
            async with pg_shop.sessions() as db:
                reader = CachedCatalogGateway(
                    ProductDBGateway(db, LocalMenuURLs()),
                    limited,
                    config,
                    CatalogReadLocks(),
                )
                if lookup == "details":
                    result = await reader.details(pg_shop.pickup, False)
                    assert (result.id, result.price) == (
                        pg_shop.pickup,
                        Decimal("99.50"),
                    )
                else:
                    page = await reader.search(ProductSearchDto(), False)
                    assert page.total == 4
                assert not [key async for key in redis_client.scan_iter(f"{prefix}:*")]

            async with pg_shop.sessions() as db:
                await db.execute(
                    update(Product)
                    .where(Product.id == pg_shop.pickup)
                    .values(price=Decimal("101.25"))
                )
                await db.commit()
            async with pg_shop.sessions() as db:
                reader = CachedCatalogGateway(
                    ProductDBGateway(db, LocalMenuURLs()),
                    redis_client,
                    config,
                    CatalogReadLocks(),
                )
                filters = ProductSearchDto(minimum=Decimal("101.25"))
                assert (await reader.details(pg_shop.pickup, False)).price == Decimal(
                    "101.25"
                )
                assert (await reader.search(filters, False)).total == 2
                assert (
                    len([key async for key in redis_client.scan_iter(f"{prefix}:*")])
                    == 2
                )
    finally:
        await redis_client.acl_deluser(account)


async def test_catalog_reads_postgres_when_redis_connection_is_unavailable(
    pg_shop, tmp_path
):
    from redis.asyncio import Redis

    async with (
        Redis(
            unix_socket_path=str(tmp_path / "offline.sock"),
            socket_connect_timeout=0.1,
        ) as disconnected,
        pg_shop.sessions() as db,
    ):
        reader = CachedCatalogGateway(
            ProductDBGateway(db, LocalMenuURLs()),
            disconnected,
            CacheConfig(base_prefix=uuid4().hex),
            CatalogReadLocks(),
        )
        page = await reader.search(ProductSearchDto(), False)
        assert page.total == 4
        details = await reader.details(pg_shop.pickup, False)
        assert details.price == Decimal("99.50")
