from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Awaitable, Callable, MutableMapping
from typing import TYPE_CHECKING, Any

from vse_po_99.infrastructure.asgi import route_template
from vse_po_99.infrastructure.logging.context import (
    reset_request_id,
    set_request_id,
)

if TYPE_CHECKING:
    from vse_po_99.config.logging import LoggingConfig

"""ASGI middleware: per-request correlation id + access logging.

Pure ASGI (not Starlette ``BaseHTTPMiddleware``) so the ``contextvar`` is set
and reset on the same task that runs the endpoint. It reads an inbound request
id header (from an upstream proxy) or mints one, exposes it on the context and
the response header, and emits a single structured access line per request --
promoted to WARNING when the request is slower than ``slow_request_ms``.
"""


logger = logging.getLogger("vse_po_99.access")

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]


class RequestIdMiddleware:
    def __init__(self, app: Any, config: LoggingConfig) -> None:
        self._app = app
        self._header = config.request_id_header.encode("latin-1").lower()
        self._access_log = config.access_log
        self._slow_ms = config.slow_request_ms

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        request_id = self._inbound_id(scope) or uuid.uuid4().hex
        token = set_request_id(request_id)
        status_code = 500
        started = time.perf_counter()

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = message.setdefault("headers", [])
                headers.append((self._header, request_id.encode("latin-1")))
            await send(message)

        try:
            await self._app(scope, receive, send_wrapper)
        finally:
            if self._access_log:
                self._log_access(scope, status_code, started)
            reset_request_id(token)

    def _inbound_id(self, scope: Scope) -> str | None:
        for name, value in scope.get("headers", ()):
            if name == self._header:
                return value.decode("latin-1")
        return None

    def _log_access(self, scope: Scope, status_code: int, started: float) -> None:
        duration_ms = (time.perf_counter() - started) * 1000
        level = logging.WARNING if duration_ms >= self._slow_ms else logging.INFO
        path = route_template(scope, default="-")
        logger.log(
            level,
            "%s %s -> %d (%.1f ms)",
            scope.get("method", "-"),
            path,
            status_code,
            duration_ms,
            extra={
                "http_method": scope.get("method"),
                "http_path": path,
                "http_status": status_code,
                "duration_ms": round(duration_ms, 1),
            },
        )
