# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Package management is via **uv** (Python 3.14). All local commands run through `uv run`.

```bash
uv sync                              # install/lock dependencies (dev group included)

# Lint / format / type-check
uv run ruff check .                  # lint (autofix with --fix)
uv run ruff format .                 # format
uv run mypy src                      # type-check (also: pyrefly, ty are installed)

# Tests (pytest, asyncio auto mode; testpaths = tests/)
uv run pytest                        # run all
uv run pytest tests/path/test_x.py::test_name   # single test

# Run the API locally (needs Postgres/Redis/RabbitMQ/S3 reachable)
uv run fastapi run src/fastapi_email_password/main.py   # entrypoint: src.fastapi_email_password.main:app
uv run taskiq worker fastapi_email_password.infrastructure.tasks.worker:broker   # background worker

# Database migrations (Alembic; DB URL comes from Settings, not alembic.ini)
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "message"

# Full stack (API + worker + migrator + Postgres/Redis/RabbitMQ/MinIO + nginx)
cp .env.example .env    # then set RESEND_API_KEY — the only var you need
docker compose -f docker-compose.dev.yml up --build
```

## Configuration

All settings come from `config/settings.py` (`Settings`, pydantic-settings). Env vars use prefix **`FEP__`** and nested
delimiter **`__`** — e.g. `FEP__POSTGRES__HOST`, `FEP__S3__BUCKET`. Loaded from `.env` if present. Each subsystem has
its own `config/*.py` model; DSNs/URLs are `@computed_field` properties built from parts. Note the mypy `prop-decorator`
code is disabled specifically to allow the `@computed_field` + `@property` pattern.

For **docker compose**, `RESEND_API_KEY` is the only secret you need to supply. `docker-compose.dev.yml` reads it from a
project-root `.env` file (git-ignored; see `.env.example`) and passes it to the app as `FEP__RESEND__API_KEY`; compose
fails fast (`${RESEND_API_KEY:?...}`) if it's unset. Every other service credential (Postgres/Redis/RabbitMQ/MinIO) is
hardcoded to its dev value in the compose file, which matches the default baked into the corresponding `config/*.py`
model — so the app reads those from its config defaults without any `FEP__*` override.

## Architecture

Clean Architecture / DDD with strict dependency direction: **controllers → application → domain**, with
**infrastructure** implementing application-defined interfaces. Wiring is done by the **Dishka** DI container.

Layers under `src/fastapi_email_password/`:

- **`domain/`** — frozen, slotted dataclasses (`User`, `Product`). No framework or IO dependencies.
- **`application/`** — the core, framework-agnostic:
    - `interfaces/` — `Protocol`s (ports). Interface Segregation is used heavily: a gateway is split into role protocols
      (`UserReader`, `UserSaver`, `UserUpdater`, `UserDeleter`, and similarly for products/storage). Interactors depend
      only on the role (s) they need. Re-exported from `interfaces/__init__.py`.
    - `interactors/` — use cases as callable classes (`__init__` injects dependencies, `async def __call__` runs the
      case). They orchestrate gateways + `TransactionManager` and raise application errors.
    - `dto/` — input/output data structures. `errors.py` — the application exception hierarchy.
- **`infrastructure/`** — concrete adapters implementing the interfaces: `db/` (SQLAlchemy async gateways, models,
  mappers, registry), `cache/`, `gateways/` (cached decorators), `auth/` (Argon2 hasher, itsdangerous session signer,
  Redis session store, 2FA codes), `rate_limiting/`, `storage/` (S3), `images/` (Pillow→WebP), `email/` (Resend client +
  webhooks), `tasks/` (Taskiq), `token/`, `migrations/` (Alembic).
- **`controllers/api/rest/v1/`** — FastAPI layer: `routers/` (endpoints), `schemas/` (Pydantic request/response),
  `dependencies/` (auth, rate limiting, pagination), `mappers/`, `exception_handlers.py`, and `router.py` (aggregates
  all v1 routers under `/api/v1`).
- **`ioc/`** — `providers.py` defines Dishka `Provider`s; `di.py` assembles them via `get_providers()`. `main.py` (API)
  and `infrastructure/tasks/worker.py` (worker) both build a container from `get_providers()`.

### Key cross-cutting patterns

- **DI scopes**: `Scope.APP` for singletons (Settings, Redis, engine/session-factory, S3 client, hashers, stores).
  `Scope.REQUEST` for per-request objects (DB `AsyncSession`, gateways, interactors).
- **`AnyOf` bindings**: one provider satisfies several interfaces at once. The DB session is bound as
  `AnyOf[AsyncSession, TransactionManager]` — so `TransactionManager` *is* the session, and interactors call
  `await trx.commit()` explicitly (interactors own the transaction boundary, not the gateways).
- **Cached gateways**: `CachedUserGateway`/`CachedProductGateway` decorate the DB gateway with a cache (`UserCache`/
  `ProductCache`), and are what the DI providers actually return for the reader/saver/updater/deleter roles.
- **Errors → HTTP**: interactors raise domain errors from `application/errors.py` (`AuthError`, `UploadError`,
  `AccessDeniedError` families). `exception_handlers.py` maps them to status codes + safe detail strings via lookup
  tables. To add an error: define it in `errors.py`, then add it to the appropriate `_STATUS_MAP`/`_DETAIL_MAP`.
  Ownership checks in interactors raise `AccessDeniedError`.
- **Background work**: Taskiq over RabbitMQ (`tasks/broker.py`, `SmartRetryMiddleware`). The worker registers task
  modules (`tasks/email.py`, `tasks/photo.py`) and shares the same DI container. Interactors enqueue via the
  `TaskManager` interface.
- **Redis** backs sessions, 2FA codes, rate limiting, one-time tokens (email verification / login / password reset,
  namespaced), upload intents, and read caches.
- **Photo upload flow**: presigned-URL based — request an upload intent → client uploads to S3/MinIO directly → complete
  (validates the object exists, converts to WebP, attaches the key to the owner). Content-type allow-list and max size
  come from `S3Config`.

### Migrations

Alembic's `env.py` pulls the DB URL from `get_settings().postgres.url` (ignore `sqlalchemy.url` in `alembic.ini`) and
uses `infrastructure/db/registry.Base.metadata` as the autogenerate target. New models must be imported into the
registry to be seen by autogenerate.
