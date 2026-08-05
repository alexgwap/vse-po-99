# Cache invalidation refactor — design

Date: 2026-08-05

## Problem

`infrastructure/gateways/` couples read-through caching with an event-driven
post-commit invalidation mechanism (`invalidation.py`,
`PostCommitInvalidator`). Every cached-gateway write (`update`, `delete`,
`set_photo_key`) calls `PostCommitInvalidator.schedule(key)`, which registers
SQLAlchemy `after_commit` / `after_soft_rollback` listeners on the session and,
on commit, fires **fire-and-forget `asyncio` background tasks** to delete cache
keys.

This machinery exists solely to guarantee *invalidate-only-after-commit* —
avoiding the race where a concurrent reader re-caches the pre-update row during
the write window. But interactors already own the transaction boundary
(`await self._trx.commit()`), so that guarantee is achievable trivially by
deleting the cache key **on the line after commit**. The event listeners,
task-set bookkeeping, rollback handling, and "no running loop" fallback are all
unnecessary.

Doing the delete inline is also *more* correct than today's code: it is awaited,
so failures can be observed and handled, instead of a background task that
silently no-ops when there is no running loop at commit time.

## Goals

- Delete the event-driven invalidation entirely (`invalidation.py`).
- Make cache invalidation explicit and in-band in interactors, immediately
  after `trx.commit()`.
- Preserve current read-caching behavior for **all** `read_by_id` callers.
- Preserve current best-effort semantics: a failed invalidation is bounded
  staleness (until TTL), never a failed request.

## Non-goals

- No change to *what* is cached (`read_by_id` only; lists / by-email / by-owner
  stay uncached).
- No change to cache key schemes, TTLs, or the Redis cache implementations.
- No new caching of read paths that are uncached today.

## Approach

Keep a **slim read-through decorator** and move **invalidation into
interactors** (chosen over deleting the gateways outright, which would spread
get/set boilerplate across every read path and drop caching on the internal
`read_by_id` calls made by update/photo interactors).

### 1. Interface Segregation for the cache protocols

Split `UserCache` / `ProductCache` into a read role and an invalidation role,
mirroring the existing `UserReader`/`UserSaver`/... split. Combined protocols
remain for the Redis implementations. The invalidator's `delete` is documented
as **best-effort, never raises** — that is its whole contract (see §3).

`application/interfaces/user_cache.py`:

```python
class UserCacheReader(Protocol):
    async def get(self, user_id: str) -> User | None: ...
    async def set(self, user: User) -> None: ...

class UserCacheInvalidator(Protocol):
    async def delete(self, user_id: str) -> None:
        """Evict the cached user. Best-effort: never raises. A failed delete
        is bounded staleness (until TTL), not a failed request."""
        ...

class UserCache(UserCacheReader, UserCacheInvalidator, Protocol): ...
```

Same shape for `ProductCache` (`ProductCacheReader` with `get`/`set`,
`ProductCacheInvalidator` with `delete`). Re-export the new roles from
`interfaces/__init__.py` and add them to `__all__`.

- Read decorator depends on `UserCacheReader` / `ProductCacheReader`.
- Write interactors depend on `UserCacheInvalidator` / `ProductCacheInvalidator`.
- `RedisUserCache` / `RedisProductCache` are unchanged (still satisfy the
  combined protocol).

### 2. Slim the cached gateways

`CachedUserGateway` / `CachedProductGateway` keep **read-through caching only**.
Remove the `session` constructor param, the `PostCommitInvalidator`, and all
`schedule(...)` calls. Write methods become plain pass-throughs to the DB
gateway.

`CachedUserGateway` after refactor:

```python
class CachedUserGateway(UserGateway):
    def __init__(self, gateway: UserGateway, cache: UserCacheReader) -> None:
        self._gateway = gateway
        self._cache = cache

    async def read_by_id(self, user_id: str) -> User | None:
        cached = await self._cache.get(user_id)
        if cached is not None:
            return cached
        user = await self._gateway.read_by_id(user_id)
        if user is not None:
            await self._cache.set(user)
        return user

    # read_by_email, read_many, create, update, set_photo_key, delete
    # all delegate straight to self._gateway with no cache interaction
```

Same for `CachedProductGateway`.

### 3. Best-effort semantics live in the adapter

No orphan helper. The swallow+log belongs in the Redis adapter's `delete`,
because `delete` is *only* ever used for invalidation — best-effort is the whole
meaning of the operation, and owning its own failure resilience is the adapter's
job. Interactors just call the port: `await self._cache.delete(id)`.

`RedisUserCache.delete` (and `RedisProductCache.delete`):

```python
async def delete(self, user_id: str) -> None:
    try:
        await self._redis.delete(self._key(user_id))
    except Exception:
        logger.warning(
            "Cache invalidation failed for %s", user_id, exc_info=True
        )
```

The `*CacheInvalidator` protocol docstring (§1) states the best-effort contract,
so every caller can rely on it without wrapping.

### 4. Invalidate in interactors (after commit)

Inject the relevant `*CacheInvalidator` and call `self._cache.delete(id)`
immediately after `await self._trx.commit()`:

| Interactor | File | Invalidate |
| --- | --- | --- |
| `UpdateUserProfileInteractor` | `interactors/user.py` | user `caller_id` |
| `DeleteUserAccountInteractor` | `interactors/user.py` | user `caller_id` |
| `UpdateProductInteractor` | `interactors/product.py` | product `product_id` |
| `DeleteProductInteractor` | `interactors/product.py` | product `product_id` |
| `CompletePhotoUploadInteractor` | `interactors/photo.py` | user **or** product `owner_id` (by owner_type) |
| `DeletePhotoInteractor` | `interactors/photo.py` | user **or** product `owner_id` (by owner_type) |

- `CreateProductInteractor` needs **no** invalidation (fresh id, never cached).
- Photo interactors touch either a user or a product, so they inject **both**
  `UserCacheInvalidator` and `ProductCacheInvalidator` and pick by `owner_type`.

Ordering within a request is safe: an interactor's own `read_by_id` (e.g. the
ownership check in `UpdateProductInteractor`) may populate the cache with the
old row, but the post-commit `delete` removes it. Cross-request the delete-
after-commit ordering is exactly what prevents a concurrent reader's stale
re-cache.

### 5. DI wiring

`ioc/providers.py`:

- `UserGatewayProvider.gateway` / `ProductGatewayProvider.gateway`: drop the
  `session` argument to the cached gateway constructors.
- Bind the cache invalidator roles so interactors can request them. Since the
  Redis caches already satisfy the combined protocol, extend the existing cache
  providers to return `AnyOf[UserCache, UserCacheReader, UserCacheInvalidator]`
  (and the product equivalent), so one singleton serves the decorator's reader
  role and the interactors' invalidator role.

### 6. Remove

- Delete `infrastructure/gateways/invalidation.py`.

## Data flow (after)

```
UpdateUserProfileInteractor.__call__
  updater.update(id, dto)          # CachedUserGateway -> DB (no cache touch)
  trx.commit()                     # session commits
  cache.delete(id)                 # awaited port call, best-effort (adapter swallows)
```

```
GetUserProfileInteractor.__call__
  reader.read_by_id(id)            # CachedUserGateway: cache hit or DB+set
```

## Error handling

- The adapter's `delete` swallows and logs any exception (bounded staleness,
  never a 500 on an already-committed write). Matches today's `_safe_delete`.
- Commit failures propagate as before (they happen before `delete`, so no
  invalidation runs on a failed write).

## Testing

`tests/` is currently empty (old `test_cache_invalidation.py` is staged for
deletion). New tests:

- `RedisUserCache.delete` / `RedisProductCache.delete` swallow a raising redis
  client and log; delete the right key on success.
- Slim `CachedUserGateway` / `CachedProductGateway`: `read_by_id` caches on
  miss, returns cached on hit; write methods delegate and do **not** touch the
  cache (fake cache records calls).
- Representative interactor test (e.g. `UpdateProductInteractor`): asserts
  `commit` is awaited before `cache.delete`, and that `delete` is called with
  the right id. A fake cache whose `delete` raises confirms the interactor still
  returns successfully.

## Files touched

- `application/interfaces/user_cache.py` — split into reader/invalidator/combined
- `application/interfaces/product_cache.py` — same
- `application/interfaces/__init__.py` — re-export + `__all__`
- `infrastructure/cache/user.py` / `infrastructure/cache/product.py` — best-effort
  swallow+log in `delete`
- `application/interactors/user.py` — invalidate after commit
- `application/interactors/product.py` — invalidate after commit
- `application/interactors/photo.py` — invalidate after commit (both caches)
- `infrastructure/gateways/cached_user.py` — slim to read-through
- `infrastructure/gateways/cached_product.py` — slim to read-through
- `infrastructure/gateways/invalidation.py` — **delete**
- `ioc/providers.py` — drop session arg; bind invalidator roles
- `tests/…` — new tests per above
