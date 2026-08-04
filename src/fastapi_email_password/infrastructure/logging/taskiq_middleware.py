"""Taskiq middleware propagating the request id into worker tasks.

The producer stamps the current request id onto the message labels (see
``TaskiqTaskManager``); here, on the worker side, we read it back into the
contextvar before the task runs and clear it afterwards, so log lines emitted
inside a task carry the same ``request_id`` as the API request that enqueued it.
"""

from __future__ import annotations

import logging
from contextvars import Token
from typing import Any

from taskiq import TaskiqMessage, TaskiqMiddleware, TaskiqResult

from fastapi_email_password.infrastructure.logging.context import (
    reset_request_id,
    set_request_id,
)

logger = logging.getLogger(__name__)

REQUEST_ID_LABEL = "request_id"


class RequestIdTaskiqMiddleware(TaskiqMiddleware):
    def __init__(self) -> None:
        super().__init__()
        # task_id -> contextvar reset token; distinct per in-flight message.
        self._tokens: dict[str, Token[str]] = {}

    def pre_execute(self, message: TaskiqMessage) -> TaskiqMessage:
        request_id = message.labels.get(REQUEST_ID_LABEL)
        if request_id:
            self._tokens[message.task_id] = set_request_id(request_id)
        logger.info("Task %s starting (id=%s)", message.task_name, message.task_id)
        return message

    def post_execute(self, message: TaskiqMessage, result: TaskiqResult[Any]) -> None:
        if result.is_err:
            logger.warning("Task %s failed (id=%s)", message.task_name, message.task_id)
        self._reset(message)

    def on_error(
        self,
        message: TaskiqMessage,
        result: TaskiqResult[Any],
        exception: BaseException,
    ) -> None:
        self._reset(message)

    def _reset(self, message: TaskiqMessage) -> None:
        token = self._tokens.pop(message.task_id, None)
        if token is not None:
            reset_request_id(token)
