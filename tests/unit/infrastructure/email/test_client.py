import json

import httpx
import pytest

from vse_po_99.config.resend import ResendConfig
from vse_po_99.infrastructure.email.client import ResendClient
from vse_po_99.infrastructure.email.errors import ResendAPIError, ResendConnectionError

pytestmark = [pytest.mark.unit, pytest.mark.asyncio]


async def test_send_uses_provider_contract_and_explicit_idempotency_key():
    def reply(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/emails"
        assert request.headers["Idempotency-Key"] == "mail-attempt"
        assert json.loads(request.content) == {
            "from": "shop@example.org",
            "to": "buyer@example.org",
            "subject": "Verification",
            "text": "synthetic",
        }
        return httpx.Response(200, json={"id": "message", "ignored": True})

    async with httpx.AsyncClient(
        base_url="https://mail.example.org", transport=httpx.MockTransport(reply)
    ) as transport:
        client = ResendClient(client=transport, config=ResendConfig())
        message = await client.send(
            sender="shop@example.org",
            to="buyer@example.org",
            subject="Verification",
            text="synthetic",
            idempotency_key="mail-attempt",
        )
    assert message.id == "message"


@pytest.mark.parametrize(
    ("payload", "message", "code"),
    [
        (
            {"name": "validation_error", "message": "invalid address"},
            "invalid address",
            "validation_error",
        ),
        (None, "gateway unavailable", None),
    ],
)
async def test_resend_error_keeps_status_and_provider_message(payload, message, code):
    def reply(request):
        if payload is not None:
            return httpx.Response(422, json=payload)
        return httpx.Response(502, text=message)

    async with httpx.AsyncClient(
        base_url="https://mail.example.org", transport=httpx.MockTransport(reply)
    ) as transport:
        client = ResendClient(client=transport, config=ResendConfig())
        with pytest.raises(ResendAPIError) as error:
            await client.get("message")
    assert error.value.status_code == (422 if payload is not None else 502)
    assert error.value.message == message
    assert error.value.code == code


async def test_connection_failure_is_distinct_from_provider_http_response():
    def reply(request):
        raise httpx.ConnectError("unavailable", request=request)

    async with httpx.AsyncClient(
        base_url="https://mail.example.org", transport=httpx.MockTransport(reply)
    ) as transport:
        client = ResendClient(client=transport, config=ResendConfig())
        with pytest.raises(ResendConnectionError, match="unavailable"):
            await client.get("message")
