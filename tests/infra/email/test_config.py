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
