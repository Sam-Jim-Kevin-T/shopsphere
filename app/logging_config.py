"""Structured JSON logging and request correlation for ShopSphere.

Designed for clean observability and root-cause diagnosis by FixFlow AI.
Sensitive values (passwords, secret keys, tokens, card numbers) are redacted
before any log record is formatted or written.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from flask import Flask, g, has_request_context, request
from flask_login import current_user

_SENSITIVE_KEY_PATTERN = re.compile(
    r"(password|passwd|secret|token|csrf|card_number|cvv|cvc|\bpin\b|authorization|cookie)",
    re.IGNORECASE,
)


def _redact_value(key: str, value: Any) -> Any:
    if _SENSITIVE_KEY_PATTERN.search(key):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {k: _redact_value(str(k), v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(key, item) for item in value]
    return value


class RequestContextFilter(logging.Filter):
    """Attach request ID, route, method, and authenticated user ID to every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if has_request_context():
            record.request_id = getattr(g, "request_id", "-")
            record.http_method = request.method
            record.request_path = request.path
            try:
                record.user_id = current_user.get_id() if current_user.is_authenticated else None
            except Exception:
                record.user_id = None
        else:
            record.request_id = getattr(record, "request_id", "system")
            record.http_method = None
            record.request_path = None
            record.user_id = getattr(record, "user_id", None)
        return True


class StructuredJsonFormatter(logging.Formatter):
    """Format log records as single-line JSON documents."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "request_id": getattr(record, "request_id", "system"),
            "event": getattr(record, "event", None),
            "message": record.getMessage(),
        }

        if getattr(record, "http_method", None):
            payload["http_method"] = record.http_method
        if getattr(record, "request_path", None):
            payload["request_path"] = record.request_path
        if getattr(record, "user_id", None) is not None:
            payload["user_id"] = record.user_id

        context = getattr(record, "context", None)
        if isinstance(context, dict):
            payload["context"] = {k: _redact_value(str(k), v) for k, v in context.items()}

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str, ensure_ascii=False)


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    message: str,
    **context: Any,
) -> None:
    """Emit a structured application log entry with sanitized context."""
    safe_context = {k: _redact_value(k, v) for k, v in context.items()}
    logger.log(
        level,
        message,
        extra={
            "event": event,
            "context": safe_context,
        },
        stacklevel=2,
    )


def configure_logging(app: Flask) -> None:
    """Set up rotating structured file logs and request-ID middleware."""
    log_dir = Path(app.config["LOG_DIR"])
    log_dir.mkdir(parents=True, exist_ok=True)

    log_level = getattr(logging, app.config.get("LOG_LEVEL", "INFO"), logging.INFO)
    app_logger = logging.getLogger("shopsphere")
    app_logger.setLevel(log_level)
    app_logger.propagate = False

    # Avoid duplicate handlers if create_app is called multiple times
    for existing in list(app_logger.handlers):
        app_logger.removeHandler(existing)
        existing.close()

    json_formatter = StructuredJsonFormatter()
    ctx_filter = RequestContextFilter()

    app_handler = RotatingFileHandler(
        log_dir / "shopsphere.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    app_handler.setLevel(log_level)
    app_handler.setFormatter(json_formatter)
    app_handler.addFilter(ctx_filter)

    error_handler = RotatingFileHandler(
        log_dir / "errors.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    error_handler.setLevel(logging.WARNING)
    error_handler.setFormatter(json_formatter)
    error_handler.addFilter(ctx_filter)

    app_logger.addHandler(app_handler)
    app_logger.addHandler(error_handler)

    if app.debug or app.config.get("CONSOLE_LOGS", False):
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(json_formatter)
        console_handler.addFilter(ctx_filter)
        app_logger.addHandler(console_handler)

    @app.before_request
    def assign_request_id() -> None:
        incoming = request.headers.get("X-Request-ID")
        g.request_id = incoming[:64] if incoming else f"req-{uuid.uuid4().hex[:12]}"

    @app.after_request
    def attach_request_id_header(response):
        req_id = getattr(g, "request_id", None)
        if req_id:
            response.headers["X-Request-ID"] = req_id
        return response
