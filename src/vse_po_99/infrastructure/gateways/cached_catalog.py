from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import asdict
from typing import TYPE_CHECKING, cast
from weakref import WeakValueDictionary

from pydantic import TypeAdapter, ValidationError
from redis.exceptions import RedisError

from vse_po_99.application.dto.product import (
    ProductDetailsDto,
    ProductPageDto,
)
from vse_po_99.application.interfaces import ProductCatalogReader
from vse_po_99.infrastructure.cache.product import catalog_generation_key

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from redis.asyncio import Redis

    from vse_po_99.application.dto.product import (
        ProductSearchDto,
    )
    from vse_po_99.config.cache import CacheConfig


class CatalogReadLocks:
    def __init__(self) -> None:
        self._locks: WeakValueDictionary[str, asyncio.Lock] = WeakValueDictionary()

    def for_key(self, key: str) -> asyncio.Lock:
        lock = self._locks.get(key)
        if lock is None:
            lock = self._locks[key] = asyncio.Lock()
        return lock


class CachedCatalogGateway(ProductCatalogReader):
    _details = TypeAdapter(ProductDetailsDto)
    _page = TypeAdapter(ProductPageDto)

    def __init__(
        self,
        gateway: ProductCatalogReader,
        redis: Redis,
        config: CacheConfig,
        locks: CatalogReadLocks,
    ) -> None:
        self._gateway = gateway
        self._redis = redis
        self._config = config
        self._locks = locks

    async def _key(self, suffix: str) -> str | None:
        try:
            value = await self._redis.get(catalog_generation_key(self._config))
        except RedisError:
            return None
        generation = cast("str | None", value) or "0"
        return f"{self._config.product_key_prefix}:catalog:{generation}:{suffix}"

    async def _read[T](self, key: str | None, adapter: TypeAdapter[T]) -> T | None:
        if key is not None:
            try:
                raw = await self._redis.get(key)
                if raw is not None:
                    return adapter.validate_json(raw)
            except RedisError, ValidationError:
                return None
        return None

    async def _write[T](self, key: str | None, adapter: TypeAdapter[T], dto: T) -> None:
        if key is not None:
            try:
                await self._redis.set(
                    key, adapter.dump_json(dto), ex=self._config.catalog_ttl_seconds
                )
            except RedisError:
                return

    async def _get_or_load[T](
        self, key: str | None, adapter: TypeAdapter[T], load: Callable[[], Awaitable[T]]
    ) -> T:
        if key is None:
            return await load()
        cached = await self._read(key, adapter)
        if cached is not None:
            return cached
        async with self._locks.for_key(key):
            cached = await self._read(key, adapter)
            if cached is not None:
                return cached
            result = await load()
            await self._write(key, adapter, result)
            return result

    async def search(self, filters: ProductSearchDto, internal: bool) -> ProductPageDto:
        if (
            internal
            or filters.sections
            or filters.offset >= 100
            or filters.sort in {"manual", "popular"}
        ):
            return await self._gateway.search(filters, internal)
        key_fields = asdict(filters)
        for field in ("minimum", "maximum"):
            if (value := key_fields[field]) is not None:
                key_fields[field] = format(value, ".2f")
        payload = json.dumps(key_fields, sort_keys=True).encode()
        key = await self._key(f"page:{hashlib.sha256(payload).hexdigest()}")
        return await self._get_or_load(
            key, self._page, lambda: self._gateway.search(filters, internal)
        )

    async def details(self, product_id: str, internal: bool) -> ProductDetailsDto:
        if internal:
            return await self._gateway.details(product_id, internal)
        key = await self._key(f"details:{product_id}")
        return await self._get_or_load(
            key, self._details, lambda: self._gateway.details(product_id, internal)
        )
