import pytest


@pytest.mark.service
def test_no_owner_writes_or_public_user_directory():
    from vse_po_99.main import app

    paths = app.openapi()["paths"]
    assert "post" not in paths.get("/api/v1/products", {})
    assert {path for path in paths if path.startswith("/api/v1/users")} == {
        "/api/v1/users/me"
    }


def test_staff_share_rights_without_admin():
    from vse_po_99.domain.access import Role

    assert {role.value for role in Role if role.works} == {
        "CHEF",
        "OPERATOR",
        "COURIER",
        "ADMIN",
    }


def test_r2_public_domain():
    from vse_po_99.config.s3 import S3Config

    assert (
        S3Config(public_origin="https://media.example.org/").public_base_url
        == "https://media.example.org"
    )


@pytest.mark.asyncio
async def test_bounded_webp():
    from io import BytesIO

    from PIL import Image

    from vse_po_99.infrastructure.images.webp import PillowImageConverter

    data = BytesIO()
    Image.new("RGB", (9000, 1)).save(data, "PNG")
    with pytest.raises(ValueError, match="dimensions"):
        await PillowImageConverter(80).to_webp(data.getvalue())


@pytest.mark.asyncio
async def test_r2_upload_uses_size_signed_put():
    from aiobotocore.session import get_session

    from vse_po_99.config.s3 import S3Config
    from vse_po_99.infrastructure.storage.s3 import S3Storage

    config = S3Config(
        endpoint_url="https://account.r2.cloudflarestorage.com", region="auto"
    )
    async with get_session().create_client(
        "s3",
        endpoint_url=str(config.endpoint_url),
        region_name="auto",
        aws_access_key_id="test",
        aws_secret_access_key=config.secret_key.get_secret_value(),
    ) as client:
        upload = await S3Storage(client, config).issue("sample.png", "image/png", 700)
        assert upload.method == "PUT"
        assert "content-length" in upload.url


@pytest.mark.service
def test_no_raw_request_target_in_uvicorn_log():
    import logging

    from vse_po_99.config.logging import LoggingConfig
    from vse_po_99.infrastructure.logging import setup_logging

    setup_logging(LoggingConfig())
    assert not logging.getLogger("uvicorn.access").isEnabledFor(logging.INFO)


@pytest.mark.service
def test_every_success_has_explicit_contract():
    from vse_po_99.main import app

    for path, operations in app.openapi()["paths"].items():
        for op in operations.values():
            if "200" not in op["responses"]:
                continue
            content = op["responses"]["200"]["content"]
            media = (
                "text/event-stream" if path.endswith("/events") else "application/json"
            )
            assert content[media]["schema"], path
