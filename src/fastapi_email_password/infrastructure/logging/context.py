"""Request/correlation-id propagation for logging.

The id lives in a :class:`contextvars.ContextVar`, so it survives across
``await`` points within a single request/task and is naturally isolated
between concurrent ones. A logging filter stamps it onto every record; the
value defaults to ``"-"`` so records emitted outside any request (startup,
worker boot) still format cleanly instead of raising ``ValueError`` on the
``%(request_id)s`` placeholder.
"""

from __future__ import annotations

import logging
from contextvars import ContextVar, Token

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
