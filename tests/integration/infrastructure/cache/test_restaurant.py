from dataclasses import replace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from vse_po_99.config.cache import CacheConfig
from vse_po_99.config.restaurant import default_restaurant_settings
from vse_po_99.infrastructure.cache.restaurant import RedisRestaurantSettingsCache
from vse_po_99.infrastructure.db.gateways.restaurant import RestaurantDBGateway
from vse_po_99.infrastructure.gateways.cached_restaurant import CachedRestaurantGateway

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


async def test_settings_refill_uses_generation_after_waiting_for_write(redis_client):
    cache = RedisRestaurantSettingsCache(
        redis_client, CacheConfig(base_prefix=uuid4().hex)
    )
    old_generation = await cache.generation()
    previous = default_restaurant_settings()
    current = replace(previous, closed=not previous.closed)
    db_gateway = AsyncMock(spec=RestaurantDBGateway)
    db_gateway.conditions.return_value = current
    db_gateway.lock_conditions_for_read.side_effect = cache.invalidate
    gateway = CachedRestaurantGateway(db_gateway, cache)

    assert await gateway.conditions() == current
    new_generation = await cache.generation()
    assert new_generation != old_generation

    await cache.set(previous, old_generation)

    assert await gateway.conditions() == current
    db_gateway.lock_conditions_for_read.assert_awaited_once()
    db_gateway.conditions.assert_awaited_once()
