import httpx
import pytest
from fastapi import FastAPI

from vse_po_99.controllers.api.rest.v1.exception_handlers import (
    _RULE_STATUS,
    register_exception_handlers,
)
from vse_po_99.domain.errors import RuleCode, require

pytestmark = pytest.mark.service


def test_every_rule_code_has_an_http_status():
    assert _RULE_STATUS.keys() == set(RuleCode)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("code", "expected_status"),
    [
        ("login_required", 401),
        ("staff_required", 403),
        ("not_found", 404),
        ("stale_version", 409),
        ("photo_size", 413),
        ("insufficient_cash", 422),
        ("media_unavailable", 503),
    ],
)
async def test_api_returns_the_public_rule_code(code, expected_status):
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/")
    def reject() -> None:
        require(False, RuleCode(code))

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://test"
    ) as client:
        response = await client.get("/")

    assert response.status_code == expected_status
    assert response.json() == {"detail": code}
