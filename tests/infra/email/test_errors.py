import httpx

from fastapi_email_password.infra.email.errors import (
    ResendAPIError,
    ResendError,
    api_error_from_response,
)


def _status_error(status_code: int, body: object) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "https://api.resend.com/emails/x")
    response = httpx.Response(status_code, json=body, request=request)
    return httpx.HTTPStatusError("boom", request=request, response=response)


def test_api_error_parses_resend_body():
    err = api_error_from_response(
        _status_error(422, {"name": "validation_error", "message": "bad from"})
    )
    assert isinstance(err, ResendAPIError)
    assert isinstance(err, ResendError)
    assert err.status_code == 422
    assert err.code == "validation_error"
    assert err.message == "bad from"


def test_api_error_falls_back_to_text_on_non_json():
    request = httpx.Request("GET", "https://api.resend.com/emails/x")
    response = httpx.Response(500, text="upstream down", request=request)
    exc = httpx.HTTPStatusError("boom", request=request, response=response)
    err = api_error_from_response(exc)
    assert err.status_code == 500
    assert err.code is None
    assert err.message == "upstream down"
