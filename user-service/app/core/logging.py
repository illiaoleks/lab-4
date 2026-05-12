"""Налаштування логування + middleware для correlation-ID.

Кожен HTTP-запит отримує унікальний request-id, який видно у логах
і повертається у заголовку відповіді `X-Request-Id`. Це фундамент
для трасування через шари (контролер → сервіс → репозиторій), а у
ЛР №4+ — крізь мікросервіси.
"""

from __future__ import annotations

import logging
import sys
import time
import uuid
from contextvars import ContextVar

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


def current_request_id() -> str:
    return _request_id_ctx.get()


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = current_request_id()
        return True


def configure_logging() -> None:
    """Налаштовує root logger один раз. Безпечно викликати повторно."""
    root = logging.getLogger()
    if getattr(root, "_app_configured", False):
        return
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)-5s [%(request_id)s] "
            "%(name)s: %(message)s",
            datefmt="%H:%M:%S",
        )
    )
    handler.addFilter(_RequestIdFilter())
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    setattr(root, "_app_configured", True)


class RequestIdMiddleware(BaseHTTPMiddleware):
    HEADER = "X-Request-Id"

    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get(self.HEADER) or uuid.uuid4().hex[:12]
        token = _request_id_ctx.set(rid)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            _request_id_ctx.reset(token)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers[self.HEADER] = rid
        logging.getLogger("http").info(
            "%s %s -> %s %.1f ms",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response


def register_logging(app: FastAPI) -> None:
    configure_logging()
    app.add_middleware(RequestIdMiddleware)
