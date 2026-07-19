import base64
import json
from datetime import UTC, datetime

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
    timestamp = datetime.now(tz=UTC)
    signature = Webhook(_SECRET).sign(msg_id, timestamp, payload.decode())
    return {
        "svix-id": msg_id,
        "svix-timestamp": str(int(timestamp.timestamp())),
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
