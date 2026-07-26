# Auth API Layer — Design

Date: 2026-07-26

## Goal

Expose every public method of `AuthService` as a REST API for demo purposes.
This covers **only the presentation/API layer** — no new services, repositories,
tests, or database migrations. The `AuthService` and all infrastructure already
exist and are considered stable.

## Constraints & Decisions

- **Request payloads:** Pydantic JSON bodies defined in
  `presentation/api/rest/v1/schemas/auth.py`.
- **Error handling:** central FastAPI exception handlers that map each
  `AuthError` subclass to an HTTP status code. Routers contain no error-mapping
  code.
- **Demo endpoints:** the throwaway endpoints in `main.py` (`/host`,
  `/set-cookie`, `/check-cookie`, `/delete-cookie`) are removed; the v1 auth
  router is mounted instead.
- **DI:** dishka, matching the existing `DishkaRoute` / `FromDishka` pattern.

## File Layout

All paths under `src/fastapi_email_password/presentation/api/rest/v1/`:

- `schemas/auth.py` — request/response Pydantic models (new).
- `routers/auth.py` — rewrite of the current broken stub with all endpoints.
- `router.py` — aggregate router that includes `auth_router` (currently empty).
- `dependencies/auth.py` — add `get_session_token` alongside existing `get_user`.
- `exception_handlers.py` — `AuthError` → HTTP mapping and registration helper (new).

And `src/fastapi_email_password/main.py` — remove demo endpoints, include the v1
router, register exception handlers.

## Endpoint Map

Twelve endpoints. `AuthService.authenticate` has no direct endpoint — it is
consumed internally by the `get_user` dependency. "Auth" = requires a valid
session cookie.

| Service method | HTTP | Path | Auth | Behaviour |
|---|---|---|---|---|
| `signup` | POST | `/auth/signup` | – | `201`, empty body |
| `check_verification_token` | GET | `/auth/verify-email/{token}` | – | peek token; `200` if valid |
| `verify_email` | POST | `/auth/verify-email` | – | consume token; `200` |
| `signin` | POST | `/auth/signin` | – | returns `{"login_token": ...}` (2FA pending) |
| `verify_2fa` | POST | `/auth/2fa/verify` | – | signs session, sets cookie, `200` |
| `get_active_sessions` | GET | `/auth/sessions` | cookie | list of sessions |
| `logout` | POST | `/auth/logout` | cookie | deletes session, clears cookie |
| `logout_all` | POST | `/auth/logout-all` | cookie | deletes all sessions |
| `logout_all_except` | POST | `/auth/logout-others` | cookie | keeps current session |
| `request_password_reset` | POST | `/auth/password-reset/request` | – | always `202` (no user enumeration) |
| `reset_password` | POST | `/auth/password-reset/confirm` | – | `200`, clears cookie |
| `change_password` | POST | `/auth/password/change` | cookie | `200` |

## Request / Response Schemas

Defined in `schemas/auth.py` (Pydantic v2, `pydantic[email]` is available):

- `SignupRequest { email: EmailStr, password: str }`
- `VerifyEmailRequest { token: str }`
- `SigninRequest { email: EmailStr, password: str }`
- `LoginTokenResponse { login_token: str }`
- `Verify2faRequest { login_token: str, code: str }`
- `SessionResponse { session_id: str, user_id: int, email: str, user_agent: str }`
  (maps from `SessionDto`)
- `PasswordResetRequest { email: EmailStr }`
- `PasswordResetConfirmRequest { token: str, new_password: str }`
- `ChangePasswordRequest { current_password: str, new_password: str }`

`GET /auth/me` returns a single `SessionResponse`; `GET /auth/sessions` returns
`list[SessionResponse]`.

## Cookie Flow

The session cookie name comes from `settings.session.cookie_name`; TTL from
`settings.session.ttl_seconds`.

1. `POST /auth/signin` returns a `login_token` in the JSON body — no cookie yet.
2. Client calls `POST /auth/2fa/verify` with that `login_token` + the emailed
   `code`. The service returns a signed session string, which the route sets as
   an HTTP-only cookie via `response.set_cookie(...)`.
3. `user_agent` for `verify_2fa` is supplied by the existing `get_user_agent`
   dependency.
4. `logout` and `reset_password` clear the cookie via `response.delete_cookie(...)`.

## Dependencies

In `dependencies/auth.py`:

- `get_user` (exists) — reads the cookie, calls `service.authenticate`, returns
  `SessionDto` or raises `401`. Supplies `user_id` / `email` to authed routes.
- `get_session_token` (new) — returns the raw signed cookie string (or `401` if
  absent). Needed by `logout`, `logout-others`, and `change_password`, which pass
  the signed session into the service.

## Error Mapping

`exception_handlers.py` registers one handler per `AuthError` subclass (or a
single handler with a lookup table). Mapping:

| Error | Status |
|---|---|
| `UserAlreadyExistsError` | 409 Conflict |
| `InvalidCredentialsError` | 401 Unauthorized |
| `EmailNotVerifiedError` | 403 Forbidden |
| `InvalidVerificationTokenError` | 400 Bad Request |
| `InvalidResetTokenError` | 400 Bad Request |
| `LoginChallengeExpiredError` | 400 Bad Request |
| `InvalidTwoFactorCodeError` | 400 Bad Request |
| `UserNotFoundError` | 404 Not Found |

Each handler returns a JSON body `{"detail": "..."}`.

## Rate Limiting

Every public (unauthenticated) endpoint is protected with the existing
`rate_limit(endpoint, max_requests, window)` dependency (keyed by client IP,
no-ops when `settings.app.rate_limit_enabled` is false). Applied per route:

| Endpoint | max_requests | window (s) |
|---|---|---|
| `POST /auth/signup` | 5 | 60 |
| `GET /auth/verify-email/{token}` | 10 | 60 |
| `POST /auth/verify-email` | 10 | 60 |
| `POST /auth/signin` | 5 | 60 |
| `POST /auth/2fa/verify` | 5 | 60 |
| `POST /auth/password-reset/request` | 3 | 60 |
| `POST /auth/password-reset/confirm` | 5 | 60 |

Authenticated endpoints (`/auth/sessions`, `/auth/logout*`,
`/auth/password/change`) are gated by the session cookie and are left without an
extra IP rate limit for this demo. The `endpoint` string passed to `rate_limit`
is unique per route so counters don't collide.

## Out of Scope

- No changes to `AuthService`, interfaces, repos, or infra.
- No tests, no migrations.
- No new rate-limiting infrastructure — only reuse of the existing `rate_limit`
  dependency.
