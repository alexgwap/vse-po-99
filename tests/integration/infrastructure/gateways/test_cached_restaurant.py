import asyncio
from dataclasses import asdict, replace
from decimal import Decimal
from uuid import uuid4

import pytest
from redis.asyncio import Redis

from tests.support.orders import LocalMenuURLs
from vse_po_99.application.dto.restaurant import RestaurantSettingsDto
from vse_po_99.application.errors import RestaurantSettingsUnavailableError
from vse_po_99.application.interactors.restaurant import (
    UpdateRestaurantSettingsInteractor,
)
from vse_po_99.config.cache import CacheConfig
from vse_po_99.infrastructure.cache.restaurant import RedisRestaurantSettingsCache
from vse_po_99.infrastructure.db.gateways.restaurant import RestaurantDBGateway
from vse_po_99.infrastructure.gateways.cached_restaurant import CachedRestaurantGateway

pytestmark = [
    pytest.mark.integration,
    pytest.mark.postgres,
    pytest.mark.redis,
    pytest.mark.asyncio,
]


async def test_settings_cache_hit_preview_and_immediate_invalidation(
    pg_shop, redis_client
):
    config = CacheConfig(base_prefix=uuid4().hex)

    def cached(db):
        return CachedRestaurantGateway(
            RestaurantDBGateway(db, LocalMenuURLs()),
            RedisRestaurantSettingsCache(redis_client, config),
        )

    async with pg_shop.sessions() as db:
        initial = await cached(db).conditions()

    updated = replace(initial, minimum=Decimal("812.34"), announcement="Новый режим")
    async with pg_shop.sessions() as db:
        gateway = cached(db)
        change = UpdateRestaurantSettingsInteractor(gateway, db)
        dto = RestaurantSettingsDto.from_json(asdict(updated))
        assert await change(dto, pg_shop.admin, preview=True) == updated
        assert await gateway.conditions() == initial
        assert not db.in_transaction()
        await change(dto, pg_shop.admin)

    async with pg_shop.sessions() as db:
        assert await cached(db).conditions() == updated
    async with pg_shop.sessions() as db:
        assert await cached(db).conditions() == updated
        assert not db.in_transaction()


async def test_settings_refill_waits_for_concurrent_commit(
    pg_shop, redis_client, monkeypatch
):
    config = CacheConfig(base_prefix=uuid4().hex)
    missing = asyncio.Event()
    lock_for_read = RestaurantDBGateway.lock_conditions_for_read

    async def observe_miss(gateway):
        missing.set()
        await lock_for_read(gateway)

    async def read():
        async with pg_shop.sessions() as db:
            gateway = CachedRestaurantGateway(
                RestaurantDBGateway(db, LocalMenuURLs()),
                RedisRestaurantSettingsCache(redis_client, config),
            )
            return await gateway.conditions()

    initial = await read()
    updated = replace(initial, closed=not initial.closed)
    monkeypatch.setattr(RestaurantDBGateway, "lock_conditions_for_read", observe_miss)

    async with (
        pg_shop.sessions() as db,
        asyncio.timeout(5),
        asyncio.TaskGroup() as tasks,
    ):
        gateway = CachedRestaurantGateway(
            RestaurantDBGateway(db, LocalMenuURLs()),
            RedisRestaurantSettingsCache(redis_client, config),
        )
        await gateway.configure(pg_shop.admin.id, updated)
        reader = tasks.create_task(read())
        await missing.wait()
        await db.commit()
    assert reader.result() == updated
    assert await read() == updated


async def test_settings_read_falls_back_and_failed_invalidation_rolls_back(
    pg_shop, tmp_path
):
    config = CacheConfig(base_prefix=uuid4().hex)
    async with (
        Redis(unix_socket_path=str(tmp_path / "offline.sock")) as disconnected,
        pg_shop.sessions() as db,
    ):
        gateway = CachedRestaurantGateway(
            RestaurantDBGateway(db, LocalMenuURLs()),
            RedisRestaurantSettingsCache(disconnected, config),
        )
        initial = await gateway.conditions()
        dto = RestaurantSettingsDto.from_json(asdict(replace(initial, closed=True)))
        change = UpdateRestaurantSettingsInteractor(gateway, db)
        with pytest.raises(RestaurantSettingsUnavailableError):
            await change(dto, pg_shop.admin)

    async with pg_shop.sessions() as db:
        assert await RestaurantDBGateway(db, LocalMenuURLs()).conditions() == initial
