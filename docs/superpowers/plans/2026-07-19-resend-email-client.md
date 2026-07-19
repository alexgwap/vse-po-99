# Resend Email Client Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a thin, fully-async infra-layer client for the Resend Email + Webhook APIs, returning typed Pydantic models, plus a Svix-based webhook verifier.

**Architecture:** A `ResendClient` wraps an injected `httpx.AsyncClient` (created and configured elsewhere by dishka — the client never creates its own). All endpoint methods funnel through one private `_request` helper that maps errors and parses JSON into Pydantic response models. Webhook verification is a separate `ResendWebhookVerifier` wrapping `svix`. Config lives in `config/resend.py`.

**Tech Stack:** Python 3.14, httpx[http2], Pydantic v2, pydantic-settings, svix, pytest + pytest-asyncio.

## Global Constraints

- Python `>=3.14`. `uuid.uuid7()` is stdlib — do not add a uuid library.
- The client **must not** create its own `httpx.AsyncClient`. It receives one via constructor injection and issues **relative** URLs (base_url/auth/http2 are set by the future dishka provider, out of scope here).
- No `__aenter__`/`__aexit__` on the client — dishka owns the httpx lifecycle.
- Return **typed Pydantic models**, never raw dicts.
- Response models use `model_config = ConfigDict(extra="ignore")` so new Resend fields don't break parsing.
- Line length 88, double quotes, ruff rule set already configured in `pyproject.toml`.
- **No git commits this session** (user instruction). Each task's final step is `git add` (stage only). The `git commit` line is shown commented-out for later; do not run it while the no-commit instruction stands.
- Run tests with the project venv: `.venv/bin/python -m pytest`.

## File Structure

- `pyproject.toml` — add `svix` dependency (modify).
- `src/fastapi_email_password/config/resend.py` — rework `ResendConfig` (modify).
- `src/fastapi_email_password/infra/email/errors.py` — exception hierarchy (create).
- `src/fastapi_email_password/infra/email/models.py` — request/response models (create).
- `src/fastapi_email_password/infra/email/client.py` — `ResendClient` (create).
- `src/fastapi_email_password/infra/email/webhooks.py` — verifier + event models (create).
- `src/fastapi_email_password/infra/email/__init__.py` — public exports (modify).
- `src/fastapi_email_password/infra/email/email.py` — delete (throwaway test client).
- `tests/infra/email/` — test modules (create).

---

### Task 1: Add `svix` dependency and rework `ResendConfig`

**Files:**
- Modify: `pyproject.toml`
- Modify: `src/fastapi_email_password/config/resend.py`
- Test: `tests/infra/email/test_config.py`

**Interfaces:**
- Produces: `ResendConfig(api_key: SecretStr, webhook_signing_secret: SecretStr, base_url: str = "https://api.resend.com", timeout_seconds: float = 10.0, user_agent: str = "FastAPI-EmailPassword/0.1")`.

- [ ] **Step 1: Write the failing test**

Create `tests/infra/email/__init__.py` (empty) and `tests/infra/email/test_config.py`:

```python
from pydantic import SecretStr

from fastapi_email_password.config.resend import ResendConfig


def test_config_defaults_and_secrets():
    config = ResendConfig(
        api_key=SecretStr("re_test"),
        webhook_signing_secret=SecretStr("whsec_test"),
    )
    assert config.api_key.get_secret_value() == "re_test"
    assert config.webhook_signing_secret.get_secret_value() == "whsec_test"
    assert config.base_url == "https://api.resend.com"
    assert config.timeout_seconds == 10.0
    assert config.user_agent == "FastAPI-EmailPassword/0.1"


def test_config_has_no_sender_fields():
    assert "sender_email" not in ResendConfig.model_fields
    assert "sender_name" not in ResendConfig.model_fields
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/infra/email/test_config.py -v`
Expected: FAIL — `ResendConfig` requires `webhook_signing_secret` / still has sender fields.

- [ ] **Step 3: Rework the config**

Replace the contents of `src/fastapi_email_password/config/resend.py`:

```python
from pydantic import BaseModel, SecretStr


class ResendConfig(BaseModel):
    api_key: SecretStr
    webhook_signing_secret: SecretStr
    base_url: str = "https://api.resend.com"
    timeout_seconds: float = 10.0
    user_agent: str = "FastAPI-EmailPassword/0.1"
```

- [ ] **Step 4: Add the svix dependency**

In `pyproject.toml`, add `"svix>=1.0"` to the `dependencies` list (keep alphabetical-ish ordering near the other libs), then install:

Run: `uv add "svix>=1.0"`
Expected: `svix` resolved and added; `.venv` updated.

- [ ] **Step 5: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/infra/email/test_config.py -v`
Expected: PASS (2 passed).

- [ ] **Step 6: Stage (commit deferred)**

```bash
git add pyproject.toml uv.lock src/fastapi_email_password/config/resend.py tests/infra/email/
# git commit -m "feat(email): rework ResendConfig and add svix dependency"
```

---

### Task 2: Error hierarchy

**Files:**
- Create: `src/fastapi_email_password/infra/email/errors.py`
- Test: `tests/infra/email/test_errors.py`

**Interfaces:**
- Produces:
  - `ResendError(Exception)` — base.
  - `ResendAPIError(ResendError)` with attrs `status_code: int`, `code: str | None`, `message: str`.
  - `ResendConnectionError(ResendError)`.
  - `ResendWebhookVerificationError(ResendError)`.
  - `api_error_from_response(exc: httpx.HTTPStatusError) -> ResendAPIError`.

- [ ] **Step 1: Write the failing test**

Create `tests/infra/email/test_errors.py`:

```python
import httpx

from fastapi_email_password.infra.email.errors import (
    ResendAPIError,
    ResendError,
    api_error_from_response,
)


def _status_error(status_code: int, body: object) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://api.resend.com/emails/x")
    response = httpx.Response(status_code, json=body, request=request)
    return httpx.HTTPStatusError("boom", request=request, response=response)


def test_api_error_parses_resend_body():
    err = api_error_from_response(
        _status_error(422, {"name": "validation_error", "message": "bad from"})
    )
    assert isinstance(err, ResendAPIError)
    assert isinstance(err, ResendError)
    assert err.status_code == 422
    assert err.code == "validation_error"
    assert err.message == "bad from"


def test_api_error_falls_back_to_text_on_non_json():
    request = httpx.Request("GET", "https://api.resend.com/emails/x")
    response = httpx.Response(500, text="upstream down", request=request)
    exc = httpx.HTTPStatusError("boom", request=request, response=response)
    err = api_error_from_response(exc)
    assert err.status_code == 500
    assert err.code is None
    assert err.message == "upstream down"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/infra/email/test_errors.py -v`
Expected: FAIL — module `errors` not found.

- [ ] **Step 3: Write the implementation**

Create `src/fastapi_email_password/infra/email/errors.py`:

```python
import httpx


class ResendError(Exception):
    """Base class for all Resend client errors."""


class ResendAPIError(ResendError):
    def __init__(
        self, *, status_code: int, code: str | None = None, message: str = ""
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"{status_code} {code or ''}: {message}".strip())


class ResendConnectionError(ResendError):
    """Raised when the request never got a response (timeout, DNS, etc.)."""


class ResendWebhookVerificationError(ResendError):
    """Raised when a webhook signature fails verification."""


def api_error_from_response(exc: httpx.HTTPStatusError) -> ResendAPIError:
    response = exc.response
    code: str | None = None
    message = response.text
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        code = body.get("name")
        message = body.get("message", message)
    return ResendAPIError(
        status_code=response.status_code, code=code, message=message
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/infra/email/test_errors.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Stage (commit deferred)**

```bash
git add src/fastapi_email_password/infra/email/errors.py tests/infra/email/test_errors.py
# git commit -m "feat(email): add Resend error hierarchy"
```

---

### Task 3: Request/response models

**Files:**
- Create: `src/fastapi_email_password/infra/email/models.py`
- Test: `tests/infra/email/test_models.py`

**Interfaces:**
- Produces:
  - `EmailAddress = str | list[str]`
  - `Tag(name: str, value: str)`
  - `AttachmentInput(filename, content, path, content_type, content_id)` — all optional str.
  - `SendEmailRequest` — fields: `from_` (alias `from`), `to: EmailAddress`, `subject: str`, `html`, `text`, `cc`, `bcc`, `reply_to`, `attachments`, `tags`, `headers`, `scheduled_at`. `model_dump(by_alias=True, exclude_none=True)` yields the Resend body.
  - `SentEmail(id: str)`
  - `Email` — `id: str` plus optional `object, message_id, to, from_ (alias "from"), created_at, subject, html, text, bcc, cc, reply_to, last_event`.
  - `EmailList(object, has_more: bool, data: list[Email])`
  - `UpdatedEmail(scheduled_at: str | None)`
  - `RetrievedAttachment(id: str, object, filename, content_type, content_id, content_disposition, download_url, expires_at, size)`
  - `AttachmentList(object, has_more: bool, data: list[RetrievedAttachment])`

- [ ] **Step 1: Write the failing test**

Create `tests/infra/email/test_models.py`:

```python
from fastapi_email_password.infra.email import models


def test_send_request_serializes_with_from_alias_and_omits_none():
    request = models.SendEmailRequest(
        from_="Acme <onboarding@resend.dev>",
        to="user@example.com",
        subject="Hi",
        text="hello",
    )
    body = request.model_dump(by_alias=True, exclude_none=True)
    assert body == {
        "from": "Acme <onboarding@resend.dev>",
        "to": "user@example.com",
        "subject": "Hi",
        "text": "hello",
    }


def test_send_request_supports_list_recipients_and_attachments():
    request = models.SendEmailRequest(
        from_="Acme <a@b.com>",
        to=["a@example.com", "b@example.com"],
        subject="Hi",
        html="<b>hi</b>",
        attachments=[models.AttachmentInput(filename="a.pdf", content="Zm9v")],
        tags=[models.Tag(name="category", value="welcome")],
    )
    body = request.model_dump(by_alias=True, exclude_none=True)
    assert body["to"] == ["a@example.com", "b@example.com"]
    assert body["attachments"] == [{"filename": "a.pdf", "content": "Zm9v"}]
    assert body["tags"] == [{"name": "category", "value": "welcome"}]


def test_email_parses_from_alias_and_ignores_extra():
    email = models.Email.model_validate(
        {
            "id": "abc",
            "from": "Acme <a@b.com>",
            "to": ["user@example.com"],
            "last_event": "delivered",
            "unknown_new_field": 123,
        }
    )
    assert email.id == "abc"
    assert email.from_ == "Acme <a@b.com>"
    assert email.last_event == "delivered"


def test_email_list_parses():
    listing = models.EmailList.model_validate(
        {"object": "list", "has_more": False, "data": [{"id": "abc"}]}
    )
    assert listing.has_more is False
    assert listing.data[0].id == "abc"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/infra/email/test_models.py -v`
Expected: FAIL — module `models` not found.

- [ ] **Step 3: Write the implementation**

Create `src/fastapi_email_password/infra/email/models.py`:

```python
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

EmailAddress = str | list[str]


class Tag(BaseModel):
    name: str
    value: str


class AttachmentInput(BaseModel):
    filename: str | None = None
    content: str | None = None
    path: str | None = None
    content_type: str | None = None
    content_id: str | None = None


class SendEmailRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from")
    to: EmailAddress
    subject: str
    html: str | None = None
    text: str | None = None
    cc: EmailAddress | None = None
    bcc: EmailAddress | None = None
    reply_to: EmailAddress | None = None
    attachments: list[AttachmentInput] | None = None
    tags: list[Tag] | None = None
    headers: dict[str, str] | None = None
    scheduled_at: str | None = None


class SentEmail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str


class Email(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    object: str | None = None
    message_id: str | None = None
    to: list[str] | None = None
    from_: str | None = Field(default=None, alias="from")
    created_at: str | None = None
    subject: str | None = None
    html: str | None = None
    text: str | None = None
    bcc: list[str] | None = None
    cc: list[str] | None = None
    reply_to: list[str] | None = None
    last_event: str | None = None


class EmailList(BaseModel):
    model_config = ConfigDict(extra="ignore")

    object: str | None = None
    has_more: bool = False
    data: list[Email] = Field(default_factory=list)


class UpdatedEmail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    scheduled_at: str | None = None


class RetrievedAttachment(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    object: str | None = None
    filename: str | None = None
    content_type: str | None = None
    content_id: str | None = None
    content_disposition: str | None = None
    download_url: str | None = None
    expires_at: str | None = None
    size: int | None = None


class AttachmentList(BaseModel):
    model_config = ConfigDict(extra="ignore")

    object: str | None = None
    has_more: bool = False
    data: list[RetrievedAttachment] = Field(default_factory=list)
```

Note: `Any` is imported for forward-compat use; if ruff flags it as unused, remove the import.

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/infra/email/test_models.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Stage (commit deferred)**

```bash
git add src/fastapi_email_password/infra/email/models.py tests/infra/email/test_models.py
# git commit -m "feat(email): add Resend request/response models"
```

---

### Task 4: `ResendClient`

**Files:**
- Create: `src/fastapi_email_password/infra/email/client.py`
- Test: `tests/infra/email/test_client.py`

**Interfaces:**
- Consumes: `ResendConfig`; `models.*`; `errors.api_error_from_response`, `ResendConnectionError`.
- Produces: `ResendClient(*, client: httpx.AsyncClient, config: ResendConfig)` with async methods:
  - `send(*, sender, to, subject, html=None, text=None, cc=None, bcc=None, reply_to=None, attachments=None, tags=None, headers=None, scheduled_at=None, idempotency_key=None) -> models.SentEmail`
  - `get(email_id: str) -> models.Email`
  - `list(limit=None, after=None, before=None) -> models.EmailList`
  - `update(email_id: str, *, scheduled_at: str) -> models.UpdatedEmail`
  - `cancel(email_id: str) -> models.Email`
  - `list_attachments(email_id: str, *, limit=None, after=None, before=None) -> models.AttachmentList`
  - `get_attachment(email_id: str, attachment_id: str) -> models.RetrievedAttachment`

- [ ] **Step 1: Write the failing test**

Create `tests/infra/email/test_client.py`:

```python
import json
import uuid

import httpx
import pytest
from pydantic import SecretStr

from fastapi_email_password.config.resend import ResendConfig
from fastapi_email_password.infra.email import models
from fastapi_email_password.infra.email.client import ResendClient
from fastapi_email_password.infra.email.errors import (
    ResendAPIError,
    ResendConnectionError,
)


def _config() -> ResendConfig:
    return ResendConfig(
        api_key=SecretStr("re_test"),
        webhook_signing_secret=SecretStr("whsec_test"),
    )


def _client(handler) -> ResendClient:
    transport = httpx.MockTransport(handler)
    http = httpx.AsyncClient(transport=transport, base_url="https://api.resend.com")
    return ResendClient(client=http, config=_config())


async def test_send_posts_body_with_idempotency_key():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["method"] = request.method
        captured["headers"] = request.headers
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "email-1"})

    client = _client(handler)
    result = await client.send(
        sender="Acme <a@b.com>",
        to="user@example.com",
        subject="Hi",
        text="hello",
    )

    assert isinstance(result, models.SentEmail)
    assert result.id == "email-1"
    assert captured["method"] == "POST"
    assert captured["url"] == "https://api.resend.com/emails"
    assert captured["body"] == {
        "from": "Acme <a@b.com>",
        "to": "user@example.com",
        "subject": "Hi",
        "text": "hello",
    }
    key = captured["headers"]["idempotency-key"]
    # A valid uuid7 was generated by default.
    assert uuid.UUID(key).version == 7


async def test_send_uses_provided_idempotency_key():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["key"] = request.headers["idempotency-key"]
        return httpx.Response(200, json={"id": "email-1"})

    client = _client(handler)
    await client.send(
        sender="Acme <a@b.com>",
        to="user@example.com",
        subject="Hi",
        text="hello",
        idempotency_key="my-key",
    )
    assert captured["key"] == "my-key"


async def test_get_returns_email():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert str(request.url) == "https://api.resend.com/emails/email-1"
        return httpx.Response(200, json={"id": "email-1", "subject": "Hi"})

    client = _client(handler)
    email = await client.get("email-1")
    assert isinstance(email, models.Email)
    assert email.subject == "Hi"


async def test_list_passes_pagination_params():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(
            200, json={"object": "list", "has_more": False, "data": []}
        )

    client = _client(handler)
    listing = await client.list(limit=10, after="cursor")
    assert isinstance(listing, models.EmailList)
    assert captured["params"] == {"limit": "10", "after": "cursor"}


async def test_update_patches_scheduled_at():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"scheduled_at": "2026-08-01T00:00:00Z"})

    client = _client(handler)
    result = await client.update("email-1", scheduled_at="2026-08-01T00:00:00Z")
    assert isinstance(result, models.UpdatedEmail)
    assert captured["method"] == "PATCH"
    assert captured["body"] == {"scheduled_at": "2026-08-01T00:00:00Z"}


async def test_cancel_posts_to_cancel_endpoint():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert str(request.url) == "https://api.resend.com/emails/email-1/cancel"
        return httpx.Response(200, json={"id": "email-1"})

    client = _client(handler)
    email = await client.cancel("email-1")
    assert email.id == "email-1"


async def test_attachments_list_and_get():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/attachments"):
            return httpx.Response(
                200,
                json={"object": "list", "has_more": False, "data": [{"id": "att-1"}]},
            )
        return httpx.Response(200, json={"id": "att-1", "filename": "a.pdf"})

    client = _client(handler)
    listing = await client.list_attachments("email-1")
    assert listing.data[0].id == "att-1"
    attachment = await client.get_attachment("email-1", "att-1")
    assert attachment.filename == "a.pdf"


async def test_api_error_raised_on_4xx():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            422, json={"name": "validation_error", "message": "bad from"}
        )

    client = _client(handler)
    with pytest.raises(ResendAPIError) as exc_info:
        await client.get("email-1")
    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "validation_error"


async def test_connection_error_wrapped():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route")

    client = _client(handler)
    with pytest.raises(ResendConnectionError):
        await client.get("email-1")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/infra/email/test_client.py -v`
Expected: FAIL — module `client` not found.

- [ ] **Step 3: Write the implementation**

Create `src/fastapi_email_password/infra/email/client.py`:

```python
import uuid

import httpx
from pydantic import BaseModel

from fastapi_email_password.config.resend import ResendConfig
from fastapi_email_password.infra.email import models
from fastapi_email_password.infra.email.errors import (
    ResendConnectionError,
    api_error_from_response,
)


class ResendClient:
    def __init__(self, *, client: httpx.AsyncClient, config: ResendConfig) -> None:
        self._client = client
        self._config = config

    async def send(
        self,
        *,
        sender: str,
        to: models.EmailAddress,
        subject: str,
        html: str | None = None,
        text: str | None = None,
        cc: models.EmailAddress | None = None,
        bcc: models.EmailAddress | None = None,
        reply_to: models.EmailAddress | None = None,
        attachments: list[models.AttachmentInput] | None = None,
        tags: list[models.Tag] | None = None,
        headers: dict[str, str] | None = None,
        scheduled_at: str | None = None,
        idempotency_key: str | None = None,
    ) -> models.SentEmail:
        request = models.SendEmailRequest(
            from_=sender,
            to=to,
            subject=subject,
            html=html,
            text=text,
            cc=cc,
            bcc=bcc,
            reply_to=reply_to,
            attachments=attachments,
            tags=tags,
            headers=headers,
            scheduled_at=scheduled_at,
        )
        key = idempotency_key or str(uuid.uuid7())
        return await self._request(
            "POST",
            "/emails",
            model=models.SentEmail,
            json=request.model_dump(by_alias=True, exclude_none=True),
            headers={"Idempotency-Key": key},
        )

    async def get(self, email_id: str) -> models.Email:
        return await self._request(
            "GET", f"/emails/{email_id}", model=models.Email
        )

    async def list(
        self,
        limit: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> models.EmailList:
        params = _params(limit=limit, after=after, before=before)
        return await self._request(
            "GET", "/emails", model=models.EmailList, params=params
        )

    async def update(
        self, email_id: str, *, scheduled_at: str
    ) -> models.UpdatedEmail:
        return await self._request(
            "PATCH",
            f"/emails/{email_id}",
            model=models.UpdatedEmail,
            json={"scheduled_at": scheduled_at},
        )

    async def cancel(self, email_id: str) -> models.Email:
        return await self._request(
            "POST", f"/emails/{email_id}/cancel", model=models.Email
        )

    async def list_attachments(
        self,
        email_id: str,
        *,
        limit: int | None = None,
        after: str | None = None,
        before: str | None = None,
    ) -> models.AttachmentList:
        params = _params(limit=limit, after=after, before=before)
        return await self._request(
            "GET",
            f"/emails/{email_id}/attachments",
            model=models.AttachmentList,
            params=params,
        )

    async def get_attachment(
        self, email_id: str, attachment_id: str
    ) -> models.RetrievedAttachment:
        return await self._request(
            "GET",
            f"/emails/{email_id}/attachments/{attachment_id}",
            model=models.RetrievedAttachment,
        )

    async def _request[T: BaseModel](
        self, method: str, url: str, *, model: type[T], **kwargs: object
    ) -> T:
        try:
            response = await self._client.request(method, url, **kwargs)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise api_error_from_response(exc) from exc
        except httpx.HTTPError as exc:
            raise ResendConnectionError(str(exc)) from exc
        return model.model_validate(response.json())


def _params(**kwargs: object) -> dict[str, object]:
    return {key: value for key, value in kwargs.items() if value is not None}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/infra/email/test_client.py -v`
Expected: PASS (9 passed).

- [ ] **Step 5: Stage (commit deferred)**

```bash
git add src/fastapi_email_password/infra/email/client.py tests/infra/email/test_client.py
# git commit -m "feat(email): add async ResendClient"
```

---

### Task 5: Webhook verifier + event models

**Files:**
- Create: `src/fastapi_email_password/infra/email/webhooks.py`
- Test: `tests/infra/email/test_webhooks.py`

**Interfaces:**
- Consumes: `ResendConfig`; `errors.ResendWebhookVerificationError`.
- Produces:
  - `ResendEventType(StrEnum)` with `SENT="email.sent"`, `DELIVERED="email.delivered"`, `BOUNCED="email.bounced"`, `COMPLAINED="email.complained"`, `FAILED="email.failed"`, `SUPPRESSED="email.suppressed"`.
  - `ResendEvent(type: str, created_at: str, data: dict[str, Any])` (extra ignored).
  - `ResendWebhookVerifier(config: ResendConfig)` with `verify(payload: bytes, headers: Mapping[str, str]) -> ResendEvent`.

- [ ] **Step 1: Write the failing test**

Create `tests/infra/email/test_webhooks.py`:

```python
import base64
import json
import time

import pytest
from pydantic import SecretStr
from svix.webhooks import Webhook

from fastapi_email_password.config.resend import ResendConfig
from fastapi_email_password.infra.email.errors import (
    ResendWebhookVerificationError,
)
from fastapi_email_password.infra.email.webhooks import (
    ResendEvent,
    ResendEventType,
    ResendWebhookVerifier,
)

# A raw base64 secret; svix accepts the "whsec_" prefix too.
_SECRET = base64.b64encode(b"resend-webhook-secret-value").decode()


def _config() -> ResendConfig:
    return ResendConfig(
        api_key=SecretStr("re_test"),
        webhook_signing_secret=SecretStr(_SECRET),
    )


def _signed_headers(payload: bytes) -> dict[str, str]:
    msg_id = "msg_123"
    timestamp = int(time.time())
    signature = Webhook(_SECRET).sign(msg_id, timestamp, payload.decode())
    return {
        "svix-id": msg_id,
        "svix-timestamp": str(timestamp),
        "svix-signature": signature,
    }


def test_verify_returns_typed_event():
    payload = json.dumps(
        {
            "type": "email.delivered",
            "created_at": "2026-07-19T00:00:00Z",
            "data": {"email_id": "email-1", "to": ["user@example.com"]},
        }
    ).encode()
    verifier = ResendWebhookVerifier(_config())

    event = verifier.verify(payload, _signed_headers(payload))

    assert isinstance(event, ResendEvent)
    assert event.type == ResendEventType.DELIVERED
    assert event.data["email_id"] == "email-1"


def test_verify_accepts_unknown_event_type():
    payload = json.dumps(
        {
            "type": "contact.created",
            "created_at": "2026-07-19T00:00:00Z",
            "data": {},
        }
    ).encode()
    verifier = ResendWebhookVerifier(_config())

    event = verifier.verify(payload, _signed_headers(payload))

    assert event.type == "contact.created"


def test_verify_raises_on_bad_signature():
    payload = json.dumps(
        {"type": "email.sent", "created_at": "x", "data": {}}
    ).encode()
    headers = _signed_headers(payload)
    headers["svix-signature"] = "v1,invalidsignature"
    verifier = ResendWebhookVerifier(_config())

    with pytest.raises(ResendWebhookVerificationError):
        verifier.verify(payload, headers)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/infra/email/test_webhooks.py -v`
Expected: FAIL — module `webhooks` not found.

- [ ] **Step 3: Write the implementation**

Create `src/fastapi_email_password/infra/email/webhooks.py`:

```python
from collections.abc import Mapping
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict
from svix.webhooks import Webhook, WebhookVerificationError

from fastapi_email_password.config.resend import ResendConfig
from fastapi_email_password.infra.email.errors import (
    ResendWebhookVerificationError,
)


class ResendEventType(StrEnum):
    SENT = "email.sent"
    DELIVERED = "email.delivered"
    BOUNCED = "email.bounced"
    COMPLAINED = "email.complained"
    FAILED = "email.failed"
    SUPPRESSED = "email.suppressed"


class ResendEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str
    created_at: str
    data: dict[str, Any]


class ResendWebhookVerifier:
    def __init__(self, config: ResendConfig) -> None:
        self._webhook = Webhook(config.webhook_signing_secret.get_secret_value())

    def verify(
        self, payload: bytes, headers: Mapping[str, str]
    ) -> ResendEvent:
        try:
            data = self._webhook.verify(payload, dict(headers))
        except WebhookVerificationError as exc:
            raise ResendWebhookVerificationError(str(exc)) from exc
        return ResendEvent.model_validate(data)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/infra/email/test_webhooks.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Stage (commit deferred)**

```bash
git add src/fastapi_email_password/infra/email/webhooks.py tests/infra/email/test_webhooks.py
# git commit -m "feat(email): add Svix webhook verifier and event models"
```

---

### Task 6: Public exports + remove throwaway client

**Files:**
- Modify: `src/fastapi_email_password/infra/email/__init__.py`
- Delete: `src/fastapi_email_password/infra/email/email.py`
- Test: `tests/infra/email/test_public_api.py`

**Interfaces:**
- Produces: a stable public surface importable from `fastapi_email_password.infra.email`.

- [ ] **Step 1: Write the failing test**

Create `tests/infra/email/test_public_api.py`:

```python
import fastapi_email_password.infra.email as email_pkg


def test_public_exports_available():
    for name in [
        "ResendClient",
        "ResendWebhookVerifier",
        "ResendEvent",
        "ResendEventType",
        "Email",
        "EmailList",
        "SentEmail",
        "UpdatedEmail",
        "RetrievedAttachment",
        "AttachmentList",
        "AttachmentInput",
        "Tag",
        "ResendError",
        "ResendAPIError",
        "ResendConnectionError",
        "ResendWebhookVerificationError",
    ]:
        assert hasattr(email_pkg, name), name


def test_throwaway_module_removed():
    import importlib.util

    assert (
        importlib.util.find_spec("fastapi_email_password.infra.email.email")
        is None
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/infra/email/test_public_api.py -v`
Expected: FAIL — exports missing and `email.py` still present.

- [ ] **Step 3: Delete the throwaway client**

Run: `git rm src/fastapi_email_password/infra/email/email.py`
Expected: file removed and staged.

- [ ] **Step 4: Write the exports**

Replace the contents of `src/fastapi_email_password/infra/email/__init__.py`:

```python
from fastapi_email_password.infra.email.client import ResendClient
from fastapi_email_password.infra.email.errors import (
    ResendAPIError,
    ResendConnectionError,
    ResendError,
    ResendWebhookVerificationError,
)
from fastapi_email_password.infra.email.models import (
    AttachmentInput,
    AttachmentList,
    Email,
    EmailList,
    RetrievedAttachment,
    SentEmail,
    Tag,
    UpdatedEmail,
)
from fastapi_email_password.infra.email.webhooks import (
    ResendEvent,
    ResendEventType,
    ResendWebhookVerifier,
)

__all__ = [
    "AttachmentInput",
    "AttachmentList",
    "Email",
    "EmailList",
    "ResendAPIError",
    "ResendClient",
    "ResendConnectionError",
    "ResendError",
    "ResendEvent",
    "ResendEventType",
    "ResendWebhookVerificationError",
    "ResendWebhookVerifier",
    "RetrievedAttachment",
    "SentEmail",
    "Tag",
    "UpdatedEmail",
]
```

- [ ] **Step 5: Run test to verify it passes**

Run: `.venv/bin/python -m pytest tests/infra/email/test_public_api.py -v`
Expected: PASS (2 passed).

- [ ] **Step 6: Run the full email test suite + linters**

Run: `.venv/bin/python -m pytest tests/infra/email/ -v`
Expected: all tests pass.

Run: `.venv/bin/python -m ruff check src/fastapi_email_password/infra/email tests/infra/email`
Expected: no errors (fix any, e.g. unused `Any` import).

- [ ] **Step 7: Stage (commit deferred)**

```bash
git add src/fastapi_email_password/infra/email/__init__.py tests/infra/email/test_public_api.py
# git commit -m "feat(email): expose public API and remove throwaway client"
```

---

## Self-Review Notes

- **Spec coverage:** config rework (T1), typed models incl. send/list/update/attachments (T3), all 7 client methods + idempotency uuid7 + error mapping (T4), svix webhook verify + event enum/models (T5), delete `email.py` + exports (T6). svix dep (T1). All spec sections covered.
- **Type consistency:** `SendEmailRequest.from_`/alias `from`, `_request[T: BaseModel]` generic, and method return types match the Interfaces blocks and are reused verbatim across tasks.
- **Deferred commits:** honored via stage-only steps per the no-commit instruction.
- **Injected-client assumption:** tests set `base_url` on the `AsyncClient` (mirroring the future provider); the client only issues relative URLs, matching the spec.
