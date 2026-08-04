import json
import logging

from fastapi_email_password.infrastructure.logging.context import (
    RequestIdFilter,
    get_request_id,
    reset_request_id,
    set_request_id,
)
from fastapi_email_password.infrastructure.logging.json_formatter import JsonFormatter


def _record(msg: str = "hi") -> logging.LogRecord:
    return logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=(),
        exc_info=None,
    )


def test_request_id_defaults_to_dash() -> None:
    assert get_request_id() == "-"
    record = _record()
    RequestIdFilter().filter(record)
    assert record.request_id == "-"


def test_request_id_reflects_contextvar() -> None:
    token = set_request_id("abc123")
    try:
        record = _record()
        RequestIdFilter().filter(record)
        assert record.request_id == "abc123"
    finally:
        reset_request_id(token)
    assert get_request_id() == "-"


def test_json_formatter_includes_core_fields_and_extras() -> None:
    formatter = JsonFormatter(service="svc")
    record = _record("hello %s")
    record.args = ("world",)
    record.request_id = "req-1"
    record.user_id = "u-9"  # caller-supplied extra
    payload = json.loads(formatter.format(record))
    assert payload["service"] == "svc"
    assert payload["message"] == "hello world"
    assert payload["request_id"] == "req-1"
    assert payload["user_id"] == "u-9"
    assert payload["level"] == "INFO"
