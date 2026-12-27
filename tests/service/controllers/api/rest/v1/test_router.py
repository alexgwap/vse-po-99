import httpx
import pytest
from dishka import Provider, Scope, make_async_container
from dishka.integrations.fastapi import FastapiProvider, setup_dishka
from fastapi import FastAPI

from vse_po_99.application.interactors.auth import AuthenticateInteractor
from vse_po_99.application.interfaces import RateLimiter
from vse_po_99.config.app import AppConfig
from vse_po_99.config.settings import Settings
from vse_po_99.controllers.api.rest.v1.router import build_v1_router
from vse_po_99.controllers.api.rest.v1.schemas.order import (
    ConfirmOrderRequest,
    CreateOrderRequest,
    PhoneOrderRequest,
)
from vse_po_99.controllers.api.rest.v1.schemas.product import ProductRequest
from vse_po_99.controllers.api.rest.v1.schemas.restaurant import (
    RestaurantSettingsRequest,
)

pytestmark = pytest.mark.service


def test_role_routes_use_configured_prefixes(app, monkeypatch):
    monkeypatch.setenv("VSE_PO_99__APP__ADMIN_API_PREFIX", "/internal/manage")
    monkeypatch.setenv("VSE_PO_99__APP__STAFF_API_PREFIX", "/operations")
    configured_app = FastAPI()
    configured_app.include_router(build_v1_router(Settings().app))

    prefixes = {
        "/api/v1/admin/": "/api/v1/internal/manage/",
        "/api/v1/staff/": "/api/v1/operations/",
    }
    original_paths = app.openapi()["paths"]
    configured_paths = configured_app.openapi()["paths"]
    expected_paths = set(original_paths)
    for path, operations in original_paths.items():
        for original, configured in prefixes.items():
            if path.startswith(original):
                new_path = configured + path.removeprefix(original)
                expected_paths.remove(path)
                expected_paths.add(new_path)
                assert configured_paths[new_path].keys() == operations.keys()
                break

    assert configured_paths.keys() == expected_paths


@pytest.mark.asyncio
async def test_rate_limits_use_full_route_templates():
    settings = Settings(app=AppConfig(staff_api_prefix="/operations"))
    endpoints = []

    class RecordingRateLimiter:
        async def is_limited(self, maximum, window, endpoint, ip):
            endpoints.append(endpoint)
            return True

    provider = Provider(scope=Scope.APP)
    provider.provide(lambda: settings, provides=Settings)
    provider.provide(lambda: object(), provides=AuthenticateInteractor)
    provider.provide(RecordingRateLimiter, provides=RateLimiter)
    container = make_async_container(provider, FastapiProvider())
    configured_app = FastAPI()
    configured_app.include_router(build_v1_router(settings.app))
    setup_dishka(container, configured_app)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=configured_app), base_url="https://test"
        ) as client:
            for path in ("/products", "/operations/products", "/operations/products/1"):
                response = await client.get("/api/v1" + path)
                assert response.status_code == 429
    finally:
        await container.close()

    assert endpoints == [
        "GET:/api/v1/products",
        "GET:/api/v1/operations/products",
        "GET:/api/v1/operations/products/{pid}",
    ]


def test_all_70_operation_contracts_are_registered(app):
    expected = {
        "get": """
            /admin/users /me/contact /me/preferences /addresses
            /auth/verify-email/{token}
            /auth/sessions /cart /favorites /events /orders/{oid} /staff/orders/{oid}
            /products /products/{pid} /staff/products /staff/products/{pid}
            /staff/queues/{screen} /orders /admin/report /admin/audit /staff/counts
            /home /sections/{slug} /pages/{slug} /admin/content /users/me
        """,
        "put": """
            /admin/users/{uid} /me/contact /me/preferences /addresses/{aid} /cart/{pid}
            /favorites/{pid} /admin/products/{pid} /staff/products/{pid}/availability
            /admin/{resource}/{pid}/photo /admin/settings /admin/content/{cid}
        """,
        "patch": "/users/me /admin/users/{uid}",
        "delete": "/addresses/{aid} /users/me",
        "post": """
            /me/email /me/email/verify /addresses /auth/register /auth/verify-email
            /auth/login /auth/2fa/verify /auth/logout /auth/logout-all
            /auth/logout-others
            /auth/password-reset/request /auth/password-reset/confirm
            /auth/password/change
            /orders/{oid}/repeat /orders /staff/orders /staff/dispatch /admin/products
            /admin/content /staff/orders/{oid}/edit /staff/orders/{oid}/claim
            /staff/orders/{oid}/release /staff/orders/{oid}/missed
            /staff/orders/{oid}/confirm
            /staff/orders/{oid}/cook /staff/orders/{oid}/ready
            /staff/orders/{oid}/dispatch
            /staff/orders/{oid}/complete /staff/orders/{oid}/issue
            /staff/orders/{oid}/cancel
        """,
    }
    paths = app.openapi()["paths"]
    operations = {
        (method, path.removeprefix("/api/v1")): operation
        for path, spec in paths.items()
        if path.startswith("/api/v1/")
        for method, operation in spec.items()
        if method in expected
    }
    assert set(operations) == {
        (method, path) for method, names in expected.items() for path in names.split()
    }
    for (method, path), operation in operations.items():
        assert operation["summary"], (method, path)
        assert "Retry-After" in operation["responses"]["429"]["headers"]
        successful = {
            status: definition
            for status, definition in operation["responses"].items()
            if status.startswith("2")
        }
        assert len(successful) == 1, (method, path)
        status, response = next(iter(successful.items()))
        if path == "/events":
            assert "text/event-stream" in response["content"]
        elif status == "204":
            assert "content" not in response
        elif status == "200" or path.endswith("/photo"):
            assert response["content"]["application/json"]["schema"]


@pytest.mark.parametrize(
    ("model", "method", "path"),
    [
        (CreateOrderRequest, "post", "/orders"),
        (PhoneOrderRequest, "post", "/staff/orders"),
        (ConfirmOrderRequest, "post", "/staff/orders/{oid}/confirm"),
        (ProductRequest, "post", "/admin/products"),
        (RestaurantSettingsRequest, "put", "/admin/settings"),
    ],
)
def test_documented_request_examples_parse(app, model, method, path):
    openapi = app.openapi()
    request = openapi["paths"]["/api/v1" + path][method]["requestBody"]
    reference = request["content"]["application/json"]["schema"]["$ref"]
    schema = openapi["components"]["schemas"][reference.split("/")[-1]]
    assert schema["description"]
    assert schema["examples"]
    for example in schema["examples"]:
        model.model_validate(example)


def test_documented_error_contracts_match_application_payloads(app):
    paths = app.openapi()["paths"]
    register = paths["/api/v1/auth/register"]["post"]["responses"]
    invalid = register["422"]["content"]["application/json"]["schema"]["anyOf"]
    assert {schema["$ref"].split("/")[-1] for schema in invalid} == {
        "InvalidInputResponse",
        "PasswordPolicyResponse",
    }

    photo = paths["/api/v1/admin/{resource}/{pid}/photo"]["put"]["responses"]
    assert "413" in photo
    events = paths["/api/v1/events"]["get"]["responses"]
    assert {"200", "401", "403", "429"} <= events.keys()
    stream = events["200"]["content"]["text/event-stream"]
    assert "event: sync" in stream["example"]
    assert "event: order" in stream["example"]
