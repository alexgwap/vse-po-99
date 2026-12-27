from pathlib import Path

import yaml


def test_private_services_and_scheduler():
    config = yaml.safe_load(Path("docker-compose.prod.yml").read_text())
    services = config["services"]
    assert {name for name, service in services.items() if service.get("ports")} == {
        "caddy"
    }
    assert "scheduler" in services
    assert "minio" not in services
    assert services["caddy"]["ports"] == [
        "${CADDY_BIND_IP:-0.0.0.0}:${HTTPS_PORT:-443}:8443/tcp"
    ]
    assert config["networks"]["proxy"]["internal"] is True
    assert {
        name
        for name, service in services.items()
        if "proxy" in service.get("networks", [])
    } == {"backend", "caddy"}


def test_caddy_origin_authentication_and_ip_boundary():
    config = Path("caddy/Caddyfile.prod").read_text()
    assert "mode require_and_verify" in config
    assert "strict_sni_host on" in config
    assert "not remote_ip {$CLOUDFLARE_PROXY_IPS}" in config
    assert "header_up X-Forwarded-For {client_ip}" in config
    assert "request>headers delete" in config
    assert r'request>uri regexp "\?.*" ""' in config
    assert "private, no-store" in config


def test_prod_has_one_uvicorn_worker_and_one_taskiq_worker():
    services = yaml.safe_load(Path("docker-compose.prod.yml").read_text())["services"]
    for service in ("backend", "worker"):
        assert services[service]["scale"] == 1
        command = services[service]["command"]
        assert command[command.index("--workers") + 1] == "1"


def test_dev_cannot_send_mail_or_touch_r2():
    services = yaml.safe_load(Path("docker-compose.dev.yml").read_text())["services"]
    for service in ("backend", "worker"):
        env = services[service]["environment"]
        assert env["VSE_PO_99__RESEND__LOCAL_MAILBOX"] == "true"
        assert env["VSE_PO_99__S3__ENDPOINT_URL"] == "http://moto:5000"


def test_runtime_cannot_use_migration_credentials():
    services = yaml.safe_load(Path("docker-compose.prod.yml").read_text())["services"]
    app = services["backend"]
    owner = services["migrator"]["environment"]["VSE_PO_99__POSTGRES__USER"]
    assert owner != app["environment"]["VSE_PO_99__POSTGRES__USER"]
    assert "env_file" not in app
    assert "VSE_PO_99_OWNER_PASSWORD" not in str(app)
    assert app["depends_on"]["grants"]["condition"] == "service_completed_successfully"


def test_no_implicit_vps_credentials():
    services = yaml.safe_load(Path("docker-compose.prod.yml").read_text())["services"]
    env = services["backend"]["environment"]
    assert env["VSE_PO_99__SESSION__COOKIE_SECURE"] == "true"
    for key in [
        "VSE_PO_99__PASSWORD__PEPPER",
        "VSE_PO_99__POSTGRES__PASSWORD",
        "VSE_PO_99__S3__SECRET_KEY",
    ]:
        assert ":?required" in env[key]
