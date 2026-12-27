"""Build and install the logging configuration from :class:`LoggingConfig`.

Called exactly once per process (API entrypoint and Taskiq worker entrypoint).
Everything routes to stdout: a human-readable formatter locally and JSON in
production (``json_logs=True``). Noisy third-party loggers are pinned to
``db_level`` so INFO app logs are not drowned out.
"""

from __future__ import annotations

import logging.config
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from vse_po_99.config.logging import LoggingConfig

_PKG = "vse_po_99.infrastructure.logging"
_JSON_FORMATTER = f"{_PKG}.json_formatter.JsonFormatter"
_TEXT_FORMATTER = f"{_PKG}.text_formatter.UtcFormatter"
_REQUEST_ID_FILTER = f"{_PKG}.context.RequestIdFilter"

# Chatty libraries we hold at db_level (WARNING by default) instead of root level.
_NOISY_LOGGERS = (
    "sqlalchemy.engine",
    "aiobotocore",
    "botocore",
    "aio_pika",
    "aiormq",
    "asyncpg",
)


def build_dict_config(cfg: LoggingConfig) -> dict[str, Any]:
    formatter = (
        {
            "()": _JSON_FORMATTER,
            "service": cfg.service,
        }
        if cfg.json_logs
        else {
            "()": _TEXT_FORMATTER,
            "fmt": cfg.format,
            "datefmt": cfg.date_format,
        }
    )

    handlers: dict[str, Any] = {
        "console": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "default",
            "filters": ["request_id"],
        }
    }
    if cfg.to_file:
        handlers["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": cfg.file_path,
            "maxBytes": cfg.max_size_bytes,
            "backupCount": cfg.file_backup_count,
            "formatter": "default",
            "filters": ["request_id"],
        }

    active_handlers = list(handlers)

    loggers: dict[str, Any] = {
        name: {"level": cfg.db_level, "handlers": active_handlers, "propagate": False}
        for name in _NOISY_LOGGERS
    }
    # uvicorn ships its own handlers; re-home them onto ours and gate access logs.
    loggers["uvicorn"] = {
        "level": cfg.level,
        "handlers": active_handlers,
        "propagate": False,
    }
    loggers["uvicorn.error"] = {
        "level": cfg.level,
        "handlers": active_handlers,
        "propagate": False,
    }
    loggers["uvicorn.access"] = {
        "level": "WARNING",  # Only RequestIdMiddleware logs sanitized paths.
        "handlers": active_handlers,
        "propagate": False,
    }

    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "request_id": {
                "()": _REQUEST_ID_FILTER,
            }
        },
        "formatters": {"default": formatter},
        "handlers": handlers,
        "loggers": loggers,
        "root": {"level": cfg.level, "handlers": active_handlers},
    }


def setup_logging(cfg: LoggingConfig) -> None:
    logging.config.dictConfig(build_dict_config(cfg))
