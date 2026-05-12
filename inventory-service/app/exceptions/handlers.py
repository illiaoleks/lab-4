"""Глобальний exception-handler шар.

Єдиний формат HTTP-помилки:

```json
{
  "timestamp": "2026-05-11T10:00:00+00:00",
  "status": 404,
  "code": "not_found",
  "message": "Equipment with id=42 not found",
  "path": "/api/equipment/42",
  "request_id": "abc123"
}
```
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from ..core.logging import current_request_id
from .errors import DomainError

logger = logging.getLogger("app.exceptions")


def _payload(status: int, code: str, message: str, path: str) -> dict:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "code": code,
        "message": message,
        "path": path,
        "request_id": current_request_id(),
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_payload(exc.status_code, exc.code, exc.message, request.url.path),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_payload(
                exc.status_code, "http_error", str(exc.detail), request.url.path
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def _pydantic(request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {"msg": "validation error"}
        loc = ".".join(str(p) for p in first.get("loc", []) if p != "body")
        message = f"{loc}: {first.get('msg', 'invalid')}" if loc else first.get(
            "msg", "invalid"
        )
        return JSONResponse(
            status_code=422,
            content=_payload(422, "request_validation", message, request.url.path),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=_payload(
                500, "internal_error", "Internal Server Error", request.url.path
            ),
        )
