from typing import Annotated

import pytest
from fastapi import Depends, FastAPI, Request  # noqa: TC002 - Runtime annotation.
from fastapi.testclient import TestClient
from pydantic import ValidationError

from vse_po_99.config.app import AppConfig
from vse_po_99.controllers.api.rest.client_ip import ClientIPMiddleware
from vse_po_99.controllers.api.rest.v1.dependencies.request_meta import get_ip


@pytest.mark.parametrize(
    ("peer", "headers", "expected"),
    [
        (
            "192.0.2.1",
            [("x-forwarded-for", "203.0.113.1"), ("x-forwarded-proto", "https")],
            ("192.0.2.1", "http"),
        ),
        (
            "::ffff:10.0.0.1",
            [("x-forwarded-for", "2001:0db8::1"), ("x-forwarded-proto", "https")],
            ("2001:db8::1", "https"),
        ),
        (
            "10.0.0.1",
            [("x-forwarded-for", "203.0.113.1, 192.0.2.1, 10.0.0.2")],
            ("192.0.2.1", "http"),
        ),
        (
            "10.0.0.1",
            [("x-forwarded-for", "203.0.113.1"), ("x-forwarded-for", "192.0.2.1")],
            ("192.0.2.1", "http"),
        ),
        (
            "10.0.0.1",
            [("x-forwarded-for", "203.0.113.1, unknown"), ("x-real-ip", "192.0.2.1")],
            ("10.0.0.1", "http"),
        ),
        ("10.0.0.1", [("cf-connecting-ip", "192.0.2.1")], ("10.0.0.1", "http")),
    ],
)
def test_forwarded_chain(peer, headers, expected):
    config = AppConfig.model_validate({"trusted_proxy_ips": ["10.0.0.0/28"]})
    client = _client(config, peer)
    assert client.get("/peer", headers=headers).json() == list(expected)


@pytest.mark.parametrize("header", ["x-real-ip", "cf-connecting-ip"])
def test_single_address_headers_require_one_valid_address_from_a_trusted_peer(header):
    config = AppConfig.model_validate(
        {"trusted_proxy_ips": ["10.0.0.1"], "client_ip_header": header}
    )
    client = _client(config, "10.0.0.1")
    assert client.get("/peer", headers={header: "::ffff:192.0.2.1"}).json()[0] == (
        "192.0.2.1"
    )
    for headers in (
        [(header, "192.0.2.1"), (header, "203.0.113.1")],
        [(header, "fe80::1%eth0")],
        [(header, "192.0.2.1:8080")],
    ):
        assert client.get("/peer", headers=headers).json()[0] == "10.0.0.1"
    direct = _client(config, "10.0.0.2")
    assert direct.get("/peer", headers={header: "192.0.2.1"}).json()[0] == "10.0.0.2"


def _client(config: AppConfig, peer: str) -> TestClient:
    app = FastAPI()
    app.add_middleware(ClientIPMiddleware, config=config)

    @app.get("/peer")
    def get_peer(request: Request, ip: Annotated[str, Depends(get_ip)]):
        return [ip, request.url.scheme]

    return TestClient(app, client=(peer, 12345))


@pytest.mark.parametrize(
    "values",
    [
        {"trusted_proxy_ips": ["0.0.0.0/0"]},
        {"trusted_proxy_ips": ["::/0"]},
        {"cors_extra_origins": ["*"]},
        {"cors_extra_origins": ["https://*.example.org"]},
        {"cors_extra_origins": ["https://shop.example.org/path"]},
    ],
)
def test_boundary_configuration_rejects_broad_or_ambiguous_values(values):
    with pytest.raises(ValidationError):
        AppConfig.model_validate(values)


def test_configured_origins_are_normalized_and_deduplicated():
    config = AppConfig(
        app_base_url="HTTPS://SHOP.Example.org:443/",
        cors_extra_origins=("https://shop.example.org", "https://admin.example.org"),
    )
    assert config.cors_origins == [
        "https://shop.example.org",
        "https://admin.example.org",
    ]


def test_cors_preflight_and_origin_guard(app):
    client = TestClient(app)
    origin = "http://localhost:5173"
    preflight = {"Access-Control-Request-Method": "POST"}
    response = client.options("/api/v1/home", headers={**preflight, "Origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert response.headers["access-control-allow-credentials"] == "true"

    foreign = "http://localhost:5173.attacker.example"
    denied = client.options("/api/v1/home", headers={**preflight, "Origin": foreign})
    assert denied.status_code == 400
    assert "access-control-allow-origin" not in denied.headers

    for headers in (
        [("Origin", foreign)],
        [("Origin", "null")],
        [("Origin", "")],
        [("Origin", origin), ("Origin", foreign)],
    ):
        response = client.post("/missing", headers=headers)
        assert response.status_code == 403
        assert "access-control-allow-origin" not in response.headers
    assert client.post("/missing", headers={"Origin": origin}).status_code == 404
    assert client.post("/missing").status_code == 404
