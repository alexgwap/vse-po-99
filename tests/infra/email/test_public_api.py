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
