from dataclasses import replace
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from vse_po_99.application.interfaces import ProductReader
from vse_po_99.config.cache import CacheConfig
from vse_po_99.domain.product import Product
from vse_po_99.infrastructure.cache.product import RedisProductCache
from vse_po_99.infrastructure.gateways.cached_product import CachedProductGateway

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


async def test_late_product_fill_cannot_overwrite_current_generation(redis_client):
    cache = RedisProductCache(redis_client, CacheConfig(base_prefix=uuid4().hex))
    previous = Product(id="product", owner_id="owner", name="Test", price=Decimal(10))
    current = replace(previous, price=Decimal(20))
    reader = AsyncMock(spec=ProductReader)
    reader.read_by_id.return_value = current
    gateway = CachedProductGateway(reader, cache)

    async def read_before_commit(product_id: str) -> Product:
        # Finish the update and refill the new generation before this read returns.
        await cache.delete(product_id)
        assert await gateway.read_by_id(product_id) == current
        return previous

    late_reader = AsyncMock(spec=ProductReader)
    late_reader.read_by_id.side_effect = read_before_commit
    late_gateway = CachedProductGateway(late_reader, cache)

    assert await late_gateway.read_by_id(previous.id) == previous
    assert await gateway.read_by_id(previous.id) == current
    reader.read_by_id.assert_awaited_once_with(previous.id)
