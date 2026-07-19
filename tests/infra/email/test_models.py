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
