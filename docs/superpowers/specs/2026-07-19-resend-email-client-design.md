# Resend Email Client — Design

Date: 2026-07-19
Status: Approved (brainstorming)

## Goal

A modern, fully async, thin **infra-layer** client for the Resend Email + Webhook
APIs. It is reused by the email service, which owns concrete flows (account
verification links, password-change links, 2FA codes, admin/special
notifications). The client itself stays generic: simple, widely-used endpoints
only, no business logic.

## Non-goals / out of scope

- Batch send, receiving (inbound) emails, domains, contacts, templates,
  audiences, broadcasts, api-keys, oauth — none of these.
- dishka provider wiring. dishka is not installed yet; the `config/ioc/*` files
  are empty stubs. This task delivers the **client + config** only. The provider
  is written later.
- Git commits (per user instruction for this session).

## Environment / facts

- Python 3.14 (`uuid.uuid7` is available in the stdlib — confirmed).
- `httpx[http2]>=0.28.1` already a dependency. HTTP/2 confirmed working against
  the Resend API endpoint.
- `svix` is **not** yet a dependency and must be added.
- Existing `infra/email/email.py` is a broken throwaway test client (nested
  methods, creates its own httpx client). It is deleted.
- Resend OpenAPI spec vendored at `infra/email/resend.yaml` (kept).

## Decisions (from brainstorming)

- Methods return **typed Pydantic models**, not raw dicts.
- Webhook verification uses the **`svix`** library (Resend signs with Svix
  headers `svix-id`, `svix-timestamp`, `svix-signature`).
- Scope: **client + config only** (no dishka wiring).

## File layout (all under `src/fastapi_email_password/infra/email/`)

- `client.py` — `ResendClient` (transport + endpoint methods)
- `models.py` — Pydantic request/response models
- `errors.py` — exception hierarchy
- `webhooks.py` — `ResendWebhookVerifier`, event models, `ResendEventType` enum
- `__init__.py` — public exports
- delete `email.py`
- keep `resend.yaml`

## Config (`config/resend.py`)

Rework `ResendConfig` (a `pydantic.BaseModel`, consistent with the existing one):

```python
class ResendConfig(BaseModel):
    api_key: SecretStr
    webhook_signing_secret: SecretStr
    base_url: str = "https://api.resend.com"
    timeout_seconds: float = 10.0
    user_agent: str = "FastAPI-EmailPassword/0.1"
```

- **Remove** `sender_email` / `sender_name` — the sender (name + email) is passed
  per-call from the service.
- `Settings.resend` already wires this config in via `pydantic-settings`
  (env prefix `FEP__`, nested delimiter `__`), so new fields become
  `FEP__RESEND__WEBHOOK_SIGNING_SECRET`, etc.

## Client behavior (`client.py`)

- Constructor: `ResendClient(*, client: httpx.AsyncClient, config: ResendConfig)`.
  It **does not create its own httpx client**.
- **Injected client assumption:** the (future) dishka provider builds a
  *dedicated Resend transport* — `httpx.AsyncClient(base_url=config.base_url,
  http2=True, timeout=config.timeout_seconds, headers={"Authorization": "Bearer
  ...", "User-Agent": ...})`. `ResendClient` therefore issues **relative** URLs
  and does not set auth/base_url itself. `config` is still held for values the
  client owns (e.g. nothing auth-related at request time; kept for cohesion and
  future use). dishka manages the client lifecycle — no `__aenter__`/`__aexit__`
  in `ResendClient`.
- A single private `_request(method, url, *, model, **kw)` helper performs the
  call, `raise_for_status()`, error mapping, and parses JSON into `model`.

### Methods → endpoints

| Method | Endpoint | Returns |
|---|---|---|
| `send(*, sender, to, subject, html=None, text=None, cc=None, bcc=None, reply_to=None, attachments=None, tags=None, headers=None, scheduled_at=None, idempotency_key=None)` | `POST /emails` | `SentEmail` |
| `get(email_id)` | `GET /emails/{email_id}` | `Email` |
| `list(limit=None, after=None, before=None)` | `GET /emails` | `EmailList` |
| `update(email_id, *, scheduled_at)` | `PATCH /emails/{email_id}` | `UpdatedEmail` |
| `cancel(email_id)` | `POST /emails/{email_id}/cancel` | `Email` |
| `list_attachments(email_id, *, limit=None, after=None, before=None)` | `GET /emails/{email_id}/attachments` | `AttachmentList` |
| `get_attachment(email_id, attachment_id)` | `GET /emails/{email_id}/attachments/{attachment_id}` | `RetrievedAttachment` |

Send specifics:

- `sender` is the full `"Name <email@domain>"` string (mapped to Resend's
  `from` field). Provided by the caller/service.
- `to` / `cc` / `bcc` / `reply_to` accept `str | list[str]`.
- **Idempotency-Key** header is always sent on `send`. Defaults to a fresh
  `str(uuid.uuid7())`; caller may override via `idempotency_key`.
- Request body is built by dumping a `SendEmailRequest` model with
  `exclude_none=True`, so unset optionals are omitted.

## Models (`models.py`)

Pydantic v2 `BaseModel`s mirroring the relevant `resend.yaml` schemas. Response
models use `model_config = ConfigDict(extra="ignore")` so Resend can add fields
without breaking parsing.

- `AttachmentInput` — `content` (base64 str) | `path`, `filename`,
  `content_type`, `content_id`. Used in send.
- `Tag` — `name`, `value`.
- `SendEmailRequest` — internal request model with `from`, `to`, `subject`,
  `html`, `text`, `cc`, `bcc`, `reply_to`, `attachments`, `tags`, `headers`,
  `scheduled_at`. `from`/`reply_to` are Python-unsafe / snake names → use
  `Field(alias=...)` + `populate_by_name`, serialize by alias.
- `SentEmail` — `{ id }` (from `POST /emails`).
- `Email` — full email object (`id`, `object`, `message_id`, `to`, `from`,
  `created_at`, `subject`, `html`, `text`, `bcc`, `cc`, `reply_to`,
  `last_event`). `last_event` typed as a `str` (or `EmailStatus` enum — optional).
- `EmailList` — `{ object, has_more, data: list[Email] }`.
- `UpdatedEmail` — `{ scheduled_at }` (echo from PATCH).
- `RetrievedAttachment` — `id`, `filename`, `content_type`, `content_id`,
  `content_disposition`, `download_url`, `expires_at`, `size`, `object`.
- `AttachmentList` — `{ object, has_more, data: list[RetrievedAttachment] }`.

## Errors (`errors.py`)

```
ResendError                      # base
├─ ResendAPIError                # non-2xx; carries status_code, code/name, message
│                                #   parsed from Resend body {name, message, statusCode}
├─ ResendConnectionError         # wraps httpx transport/timeout errors
└─ ResendWebhookVerificationError
```

`_request` maps `httpx.HTTPStatusError` → `ResendAPIError` (best-effort parse of
the JSON error body; falls back to raw text) and other `httpx.HTTPError` →
`ResendConnectionError`.

## Webhooks (`webhooks.py`)

- `ResendWebhookVerifier(config: ResendConfig)` wraps
  `svix.webhooks.Webhook(config.webhook_signing_secret.get_secret_value())`.
- `verify(payload: bytes, headers: Mapping[str, str]) -> ResendEvent`:
  verifies the Svix signature + timestamp tolerance, then parses the payload
  into a typed event. Raises `ResendWebhookVerificationError` on any svix
  `WebhookVerificationError`.
- `ResendEventType` — `StrEnum` of the delivery-lifecycle events this project
  cares about: `email.sent`, `email.delivered`, `email.bounced`,
  `email.complained`, `email.failed`, `email.suppressed`.
- Event models: a base `ResendEvent` (`type`, `created_at`, `data`) with typed
  `data` for the handled events; unknown/unhandled `type` values still parse
  into a generic `ResendEvent` (data kept as a dict) so the **service** decides
  what to act on. Verification lives in infra; routing/handling stays in the
  email service.

## Public API (`__init__.py`)

Export: `ResendClient`, `ResendWebhookVerifier`, `ResendEventType`,
`ResendEvent`, the response models (`Email`, `EmailList`, `SentEmail`,
`UpdatedEmail`, `RetrievedAttachment`, `AttachmentList`), send inputs
(`AttachmentInput`, `Tag`), and the error types.

## Testing

Unit tests only, no live API calls:

- `httpx.MockTransport` driving an `AsyncClient` for each method: asserts request
  method/URL/headers (incl. Idempotency-Key present + overridable), request body
  shape (aliases, `exclude_none`), and correct response-model parsing.
- Error mapping: 4xx/5xx JSON body → `ResendAPIError` with parsed fields;
  transport error → `ResendConnectionError`.
- Webhook verify: a valid svix-signed payload parses to the right event type;
  tampered signature raises `ResendWebhookVerificationError`; unknown event type
  falls back to the generic event.
```
