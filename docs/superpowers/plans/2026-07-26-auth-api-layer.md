# Auth API Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expose all 12 externally-meaningful `AuthService` operations as a REST API under `/auth`, with Pydantic request/response schemas, central error handling, cookie-based sessions, and IP rate limiting on public endpoints.

**Architecture:** FastAPI presentation layer over an existing clean-architecture `AuthService`. Routes use dishka's `DishkaRoute` to inject `AuthService`/`Settings`. Domain `AuthError` subclasses raised by the service are translated to HTTP responses by app-level exception handlers, so routers stay free of error-mapping code. Sessions are carried in an HTTP-only signed cookie.

**Tech Stack:** Python 3.14, FastAPI, dishka (DI), Pydantic v2 (`pydantic[email]`), Redis/Postgres infra (already wired). Package/dependency management via `uv`.

## Global Constraints

- Scope is **the presentation/API layer only**: no changes to `AuthService`, interfaces, repos, or infra; no tests; no migrations.
- Request bodies are Pydantic JSON models in `presentation/api/rest/v1/schemas/auth.py`.
- Error→HTTP mapping lives only in central exception handlers, never inline in routers.
- Reuse the existing `rate_limit(endpoint, max_requests, window)` dependency; do not build new rate-limiting infra.
- Session cookie name = `settings.session.cookie_name`; cookie max-age = `settings.session.ttl_seconds`.
- Follow existing patterns: `DishkaRoute` router, `FromDishka[...]` params, `@inject` on `Depends` helpers.
- All shell commands run from the repo root via `uv run ...`.

## File Structure

Paths under `src/fastapi_email_password/`:

- `presentation/api/rest/v1/schemas/auth.py` — **create**: request/response Pydantic models.
- `presentation/api/rest/v1/dependencies/auth.py` — **modify**: add `get_session_token` next to existing `get_user`.
- `presentation/api/rest/v1/exception_handlers.py` — **create**: `AuthError`→HTTP mapping + `register_exception_handlers(app)`.
- `presentation/api/rest/v1/routers/auth.py` — **rewrite**: the 12 endpoints (currently a broken stub).
- `presentation/api/rest/v1/router.py` — **create/fill** (currently empty): aggregate `v1_router` that includes `auth_router`.
- `main.py` — **modify**: remove demo endpoints, mount `v1_router`, call `register_exception_handlers`.

---

### Task 1: Request/response schemas

**Files:**
- Create: `src/fastapi_email_password/presentation/api/rest/v1/schemas/auth.py`

**Interfaces:**
- Consumes: `SessionDto` from `fastapi_email_password.application.dto.session`.
- Produces: `SignupRequest`, `VerifyEmailRequest`, `SigninRequest`, `LoginTokenResponse`, `Verify2faRequest`, `SessionResponse` (with classmethod `from_dto(dto: SessionDto) -> SessionResponse`), `PasswordResetRequest`, `PasswordResetConfirmRequest`, `ChangePasswordRequest`.

- [ ] **Step 1: Write the schemas file**

```python
from __future__ import annotations

from pydantic import BaseModel, EmailStr

from fastapi_email_password.application.dto.session import SessionDto


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class VerifyEmailRequest(BaseModel):
    token: str


class SigninRequest(BaseModel):
    email: EmailStr
    password: str


class LoginTokenResponse(BaseModel):
    login_token: str


class Verify2faRequest(BaseModel):
    login_token: str
    code: str


class SessionResponse(BaseModel):
    session_id: str
    user_id: int
    email: str
    user_agent: str

    @classmethod
    def from_dto(cls, dto: SessionDto) -> SessionResponse:
        return cls(
            session_id=dto.session_id,
            user_id=dto.user_id,
            email=dto.email,
            user_agent=dto.user_agent,
        )


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirmRequest(BaseModel):
    token: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
```

- [ ] **Step 2: Verify it imports and lints**

Run: `uv run python -c "from fastapi_email_password.presentation.api.rest.v1.schemas.auth import SessionResponse, SignupRequest"`
Then: `uv run ruff check src/fastapi_email_password/presentation/api/rest/v1/schemas/auth.py`
Expected: import prints nothing (success); ruff reports "All checks passed".

- [ ] **Step 3: Commit**

```bash
git add src/fastapi_email_password/presentation/api/rest/v1/schemas/auth.py
git commit -m "feat(auth-api): add request/response schemas"
```

---

### Task 2: `get_session_token` dependency

**Files:**
- Modify: `src/fastapi_email_password/presentation/api/rest/v1/dependencies/auth.py`

**Interfaces:**
- Consumes: existing `get_user` (unchanged) in the same module; `Settings` via dishka.
- Produces: `async def get_session_token(request, settings) -> str` — returns the raw signed session cookie string, raises `HTTPException(401)` if the cookie is absent. Decorated with `@inject`.

- [ ] **Step 1: Add the dependency**

Append to `dependencies/auth.py` (keep existing imports; add `Request`, `HTTPException`, `status`, `Settings` if not already imported — they already are):

```python
@inject
async def get_session_token(
    request: Request,
    settings: FromDishka[Settings],
) -> str:
    token = request.cookies.get(settings.session.cookie_name)
    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return token
```

- [ ] **Step 2: Verify it imports and lints**

Run: `uv run python -c "from fastapi_email_password.presentation.api.rest.v1.dependencies.auth import get_user, get_session_token"`
Then: `uv run ruff check src/fastapi_email_password/presentation/api/rest/v1/dependencies/auth.py`
Expected: import succeeds; ruff passes.

- [ ] **Step 3: Commit**

```bash
git add src/fastapi_email_password/presentation/api/rest/v1/dependencies/auth.py
git commit -m "feat(auth-api): add get_session_token dependency"
```

---

### Task 3: Central exception handlers

**Files:**
- Create: `src/fastapi_email_password/presentation/api/rest/v1/exception_handlers.py`

**Interfaces:**
- Consumes: `AuthError` subclasses from `fastapi_email_password.application.services.errors`.
- Produces: `register_exception_handlers(app: FastAPI) -> None`.

- [ ] **Step 1: Write the handlers file**

```python
from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from fastapi_email_password.application.services.errors import (
    AuthError,
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidResetTokenError,
    InvalidTwoFactorCodeError,
    InvalidVerificationTokenError,
    LoginChallengeExpiredError,
    UserAlreadyExistsError,
    UserNotFoundError,
)

_STATUS_MAP: dict[type[AuthError], int] = {
    UserAlreadyExistsError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    EmailNotVerifiedError: status.HTTP_403_FORBIDDEN,
    InvalidVerificationTokenError: status.HTTP_400_BAD_REQUEST,
    InvalidResetTokenError: status.HTTP_400_BAD_REQUEST,
    LoginChallengeExpiredError: status.HTTP_400_BAD_REQUEST,
    InvalidTwoFactorCodeError: status.HTTP_400_BAD_REQUEST,
    UserNotFoundError: status.HTTP_404_NOT_FOUND,
}


async def _handle_auth_error(_: Request, exc: AuthError) -> JSONResponse:
    status_code = _STATUS_MAP.get(type(exc), status.HTTP_400_BAD_REQUEST)
    detail = exc.__doc__ or "Authentication error"
    return JSONResponse(status_code=status_code, content={"detail": detail.strip()})


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AuthError, _handle_auth_error)  # type: ignore[arg-type]
```

Note: registering the base `AuthError` catches every subclass; `_STATUS_MAP` resolves the specific status by exact type, falling back to 400.

- [ ] **Step 2: Verify it imports and lints**

Run: `uv run python -c "from fastapi_email_password.presentation.api.rest.v1.exception_handlers import register_exception_handlers"`
Then: `uv run ruff check src/fastapi_email_password/presentation/api/rest/v1/exception_handlers.py`
Expected: import succeeds; ruff passes.

- [ ] **Step 3: Commit**

```bash
git add src/fastapi_email_password/presentation/api/rest/v1/exception_handlers.py
git commit -m "feat(auth-api): map AuthError subclasses to HTTP responses"
```

---

### Task 4: Auth router (all 12 endpoints)

**Files:**
- Modify (full rewrite): `src/fastapi_email_password/presentation/api/rest/v1/routers/auth.py`

**Interfaces:**
- Consumes: `AuthService` (via `FromDishka`); schemas from Task 1; `get_user`, `get_session_token` from Task 2; existing `get_user_agent` dependency; existing `rate_limit` dependency.
- Produces: `auth_router: APIRouter` (prefix `/auth`).

- [ ] **Step 1: Rewrite `routers/auth.py`**

```python
from typing import Annotated

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, Depends, Response, status

from fastapi_email_password.application.dto.session import SessionDto
from fastapi_email_password.application.services.auth import AuthService
from fastapi_email_password.config.settings import Settings
from fastapi_email_password.presentation.api.rest.v1.dependencies.auth import (
    get_session_token,
    get_user,
)
from fastapi_email_password.presentation.api.rest.v1.dependencies.get_user_agent import (
    get_user_agent,
)
from fastapi_email_password.presentation.api.rest.v1.dependencies.rate_limit import (
    rate_limit,
)
from fastapi_email_password.presentation.api.rest.v1.schemas.auth import (
    ChangePasswordRequest,
    LoginTokenResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    SessionResponse,
    SigninRequest,
    SignupRequest,
    Verify2faRequest,
    VerifyEmailRequest,
)

auth_router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    route_class=DishkaRoute,
)


@auth_router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    dependencies=[rate_limit("auth_signup", 5, 60)],
)
async def signup(body: SignupRequest, service: FromDishka[AuthService]) -> None:
    await service.signup(body.email, body.password)


@auth_router.get(
    "/verify-email/{token}",
    dependencies=[rate_limit("auth_verify_email_check", 10, 60)],
)
async def check_verification_token(
    token: str, service: FromDishka[AuthService]
) -> dict[str, bool]:
    await service.check_verification_token(token)
    return {"valid": True}


@auth_router.post(
    "/verify-email",
    dependencies=[rate_limit("auth_verify_email", 10, 60)],
)
async def verify_email(
    body: VerifyEmailRequest, service: FromDishka[AuthService]
) -> None:
    await service.verify_email(body.token)


@auth_router.post(
    "/signin",
    dependencies=[rate_limit("auth_signin", 5, 60)],
)
async def signin(
    body: SigninRequest, service: FromDishka[AuthService]
) -> LoginTokenResponse:
    login_token = await service.signin(body.email, body.password)
    return LoginTokenResponse(login_token=login_token)


@auth_router.post(
    "/2fa/verify",
    dependencies=[rate_limit("auth_2fa_verify", 5, 60)],
)
async def verify_2fa(
    body: Verify2faRequest,
    response: Response,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
    user_agent: Annotated[str, Depends(get_user_agent)],
) -> None:
    signed_session = await service.verify_2fa(
        body.login_token, body.code, user_agent
    )
    response.set_cookie(
        key=settings.session.cookie_name,
        value=signed_session,
        max_age=settings.session.ttl_seconds,
        httponly=True,
        samesite="lax",
    )


@auth_router.get("/sessions")
async def get_active_sessions(
    service: FromDishka[AuthService],
    user: Annotated[SessionDto, Depends(get_user)],
) -> list[SessionResponse]:
    sessions = await service.get_active_sessions(user.user_id)
    return [SessionResponse.from_dto(s) for s in sessions]


@auth_router.post("/logout")
async def logout(
    response: Response,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
    signed_session: Annotated[str, Depends(get_session_token)],
) -> None:
    await service.logout(signed_session)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/logout-all")
async def logout_all(
    service: FromDishka[AuthService],
    response: Response,
    settings: FromDishka[Settings],
    user: Annotated[SessionDto, Depends(get_user)],
) -> None:
    await service.logout_all(user.user_id)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/logout-others")
async def logout_others(
    service: FromDishka[AuthService],
    user: Annotated[SessionDto, Depends(get_user)],
    signed_session: Annotated[str, Depends(get_session_token)],
) -> None:
    await service.logout_all_except(user.user_id, signed_session)


@auth_router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[rate_limit("auth_password_reset_request", 3, 60)],
)
async def request_password_reset(
    body: PasswordResetRequest, service: FromDishka[AuthService]
) -> None:
    await service.request_password_reset(body.email)


@auth_router.post(
    "/password-reset/confirm",
    dependencies=[rate_limit("auth_password_reset_confirm", 5, 60)],
)
async def reset_password(
    body: PasswordResetConfirmRequest,
    response: Response,
    service: FromDishka[AuthService],
    settings: FromDishka[Settings],
) -> None:
    await service.reset_password(body.token, body.new_password)
    response.delete_cookie(key=settings.session.cookie_name)


@auth_router.post("/password/change")
async def change_password(
    body: ChangePasswordRequest,
    service: FromDishka[AuthService],
    user: Annotated[SessionDto, Depends(get_user)],
    signed_session: Annotated[str, Depends(get_session_token)],
) -> None:
    await service.change_password(
        user.user_id,
        body.current_password,
        body.new_password,
        signed_session,
    )
```

- [ ] **Step 2: Verify it imports and lints**

Run: `uv run python -c "from fastapi_email_password.presentation.api.rest.v1.routers.auth import auth_router; print(len(auth_router.routes))"`
Then: `uv run ruff check src/fastapi_email_password/presentation/api/rest/v1/routers/auth.py`
Expected: prints `12`; ruff passes.

- [ ] **Step 3: Commit**

```bash
git add src/fastapi_email_password/presentation/api/rest/v1/routers/auth.py
git commit -m "feat(auth-api): implement all auth endpoints"
```

---

### Task 5: Aggregate router and wire into the app

**Files:**
- Create/fill: `src/fastapi_email_password/presentation/api/rest/v1/router.py`
- Modify: `src/fastapi_email_password/main.py`

**Interfaces:**
- Consumes: `auth_router` from Task 4; `register_exception_handlers` from Task 3.
- Produces: `v1_router: APIRouter` (prefix `/api/v1`) including `auth_router`.

- [ ] **Step 1: Write `router.py`**

```python
from fastapi import APIRouter

from fastapi_email_password.presentation.api.rest.v1.routers.auth import auth_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
```

- [ ] **Step 2: Rewrite `main.py`**

Remove the four demo endpoints (`/host`, `/set-cookie`, `/check-cookie`, `/delete-cookie`) and the now-unused `Depends`, `Request`, `Response`, `Annotated`, `get_ip`, `get_user_agent`, `rate_limit` imports. Result:

```python
from contextlib import asynccontextmanager

from dishka import make_async_container
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI

from fastapi_email_password.config.ioc.di import get_providers
from fastapi_email_password.presentation.api.rest.v1.exception_handlers import (
    register_exception_handlers,
)
from fastapi_email_password.presentation.api.rest.v1.router import v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await app.state.dishka_container.close()


app = FastAPI(lifespan=lifespan)

container = make_async_container(
    *get_providers(),
    FastapiProvider(),
)
setup_dishka(container, app)

register_exception_handlers(app)
app.include_router(v1_router)
```

- [ ] **Step 3: Verify import, lint, and type-check**

Run: `uv run python -c "from fastapi_email_password.main import app; print([r.path for r in app.routes if getattr(r, 'path', '').startswith('/api/v1')])"`
Then: `uv run ruff check src/fastapi_email_password`
Then: `uv run mypy src/fastapi_email_password/presentation src/fastapi_email_password/main.py`
Expected: the print lists all 12 `/api/v1/auth/...` paths; ruff passes; mypy reports no errors in the changed files.

- [ ] **Step 4: Live smoke check (OpenAPI)**

Start the app in the background and confirm the schema exposes the auth routes (this needs no DB/Redis — it only reads the OpenAPI spec):

```bash
uv run uvicorn fastapi_email_password.main:app --port 8001 &
sleep 3
curl -s http://127.0.0.1:8001/openapi.json | uv run python -c "import sys, json; paths=json.load(sys.stdin)['paths']; print('\n'.join(sorted(p for p in paths if p.startswith('/api/v1/auth'))))"
kill %1
```

Expected: lists all 12 auth paths (`/api/v1/auth/signup`, `/api/v1/auth/signin`, `/api/v1/auth/2fa/verify`, `/api/v1/auth/verify-email`, `/api/v1/auth/verify-email/{token}`, `/api/v1/auth/sessions`, `/api/v1/auth/logout`, `/api/v1/auth/logout-all`, `/api/v1/auth/logout-others`, `/api/v1/auth/password-reset/request`, `/api/v1/auth/password-reset/confirm`, `/api/v1/auth/password/change`).

- [ ] **Step 5: Commit**

```bash
git add src/fastapi_email_password/presentation/api/rest/v1/router.py src/fastapi_email_password/main.py
git commit -m "feat(auth-api): mount v1 router and register exception handlers"
```

---

## Self-Review Notes

- **Spec coverage:** all 12 endpoints from the spec's endpoint map are in Task 4; schemas (Task 1) cover every request/response type; rate-limit table (spec) is applied per route in Task 4; central error mapping (spec) is Task 3; demo-endpoint removal + router mount (spec) is Task 5; `get_session_token` (spec Dependencies) is Task 2. `authenticate`/`/auth/me` intentionally has no endpoint.
- **Type consistency:** `SessionResponse.from_dto`, `LoginTokenResponse.login_token`, `get_session_token`, `get_user`, and `v1_router` names are used identically across tasks.
- **Cookie name/TTL:** always `settings.session.cookie_name` / `settings.session.ttl_seconds`.
