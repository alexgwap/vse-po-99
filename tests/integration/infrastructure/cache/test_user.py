from uuid import uuid4

import pytest

from vse_po_99.config.cache import CacheConfig
from vse_po_99.domain.user import User
from vse_po_99.infrastructure.cache.user import RedisUserCache

pytestmark = [pytest.mark.integration, pytest.mark.redis, pytest.mark.asyncio]


async def test_late_profile_fill_cannot_overwrite_current_generation(redis_client):
    settings = CacheConfig(base_prefix=uuid4().hex)
    cache = RedisUserCache(redis_client, settings)
    profile = User(
        id=str(uuid4()),
        email="test@example.org",
        first_name="Before",
        last_name="Test",
        is_verified=True,
        password_hash=uuid4().hex,
    )
    old_generation = await cache.generation(profile.id)
    assert old_generation is not None
    assert await cache.get(profile.id, old_generation) is None
    await cache.set(profile, old_generation)
    assert await cache.get(profile.id, old_generation) is not None

    await cache.delete(profile.id)
    new_generation = await cache.generation(profile.id)
    assert new_generation is not None
    assert new_generation != old_generation
    current = User(
        id=profile.id,
        email=profile.email,
        first_name="After",
        last_name=profile.last_name,
        is_verified=True,
        password_hash=uuid4().hex,
    )
    await cache.set(current, new_generation)
    await cache.set(profile, old_generation)

    assert await cache.get(profile.id, old_generation) is None
    cached = await cache.get(profile.id, new_generation)
    assert cached is not None
    assert cached.first_name == "After"
    assert cached.password_hash == ""
