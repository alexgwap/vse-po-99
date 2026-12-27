from __future__ import annotations

import logging
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from contextvars import Token

_DEFAULT = "-"

request_id_var: ContextVar[str] = ContextVar("request_id", default=_DEFAULT)


def get_request_id() -> str:
    return request_id_var.get()


def set_request_id(value: str) -> Token[str]:
    return request_id_var.set(value)


def reset_request_id(token: Token[str]) -> None:
    request_id_var.reset(token)


class RequestIdFilter(logging.Filter):
    """Attach the current request id to every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True
