"""API Gateway — єдина точка входу для трьох мікросервісів.

Маршрутизація по URL-prefix:
  /api/persons*      → user-service
  /api/auditoriums*  → inventory-service
  /api/equipment*    → inventory-service
  /api/transfers*    → transfer-service
  /api/operations*   → transfer-service

Внутрішній endpoint `/api/internal/*` явно НЕ проксіюємо ззовні —
це частина service-to-service контракту.

Власні endpoint-и Gateway:
  /                            — index;
  /health                       — агрегований звіт по всім upstream;
  /health/live                  — liveness;
  /health/ready                 — readiness (всі upstream UP);
  /api/gateway/services         — список upstream + URL.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Tuple

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from .config import get_settings


logger = logging.getLogger("gateway")
_REQUEST_ID_HEADER = "X-Request-Id"


def _route_upstream(path: str) -> str | None:
    s = get_settings()
    if path.startswith("/api/persons"):
        return s.user_service_url
    if path.startswith("/api/auditoriums") or path.startswith("/api/equipment"):
        return s.inventory_service_url
    if path.startswith("/api/transfers") or path.startswith("/api/operations"):
        return s.transfer_service_url
    return None


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="api-gateway",
        version=settings.app_version,
        description=(
            "Єдина точка входу до мікросервісної системи «Облік техніки». "
            f"Профіль: {settings.profile}."
        ),
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        rid = request.headers.get(_REQUEST_ID_HEADER) or uuid.uuid4().hex[:12]
        response = await call_next(request)
        response.headers[_REQUEST_ID_HEADER] = rid
        return response

    @app.get("/")
    def root() -> dict:
        return {
            "docs": "/docs",
            "health": "/health",
            "services": "/api/gateway/services",
        }

    @app.get("/health/live")
    def liveness() -> dict:
        return {"status": "UP", "service": settings.app_name}

    async def _ping(url: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=1.5) as c:
                r = await c.get(f"{url.rstrip('/')}/health/live")
            return r.status_code == 200
        except Exception:
            return False

    @app.get("/health/ready")
    async def readiness() -> JSONResponse:
        s = get_settings()
        u, i, t = await asyncio.gather(
            _ping(s.user_service_url),
            _ping(s.inventory_service_url),
            _ping(s.transfer_service_url),
        )
        ok = u and i and t
        return JSONResponse(
            status_code=200 if ok else 503,
            content={
                "status": "UP" if ok else "DOWN",
                "components": {
                    "user_service": "UP" if u else "DOWN",
                    "inventory_service": "UP" if i else "DOWN",
                    "transfer_service": "UP" if t else "DOWN",
                },
                "profile": s.profile,
            },
        )

    @app.get("/health")
    async def health() -> JSONResponse:
        s = get_settings()
        async def _full(url: str) -> Tuple[bool, dict]:
            try:
                async with httpx.AsyncClient(timeout=1.5) as c:
                    r = await c.get(f"{url.rstrip('/')}/health")
                if r.status_code == 200:
                    return True, r.json()
                return False, {"status": "DOWN", "http_status": r.status_code}
            except Exception as e:
                return False, {"status": "DOWN", "error": str(e)}

        (u_ok, u_body), (i_ok, i_body), (t_ok, t_body) = await asyncio.gather(
            _full(s.user_service_url),
            _full(s.inventory_service_url),
            _full(s.transfer_service_url),
        )
        any_down = not (u_ok and i_ok and t_ok)
        return JSONResponse(
            status_code=200 if not any_down else 503,
            content={
                "status": "UP" if not any_down else "DEGRADED",
                "service": s.app_name,
                "profile": s.profile,
                "components": {
                    "user_service": u_body,
                    "inventory_service": i_body,
                    "transfer_service": t_body,
                },
            },
        )

    @app.get("/api/gateway/services")
    def list_services() -> dict:
        s = get_settings()
        return {
            "user_service": s.user_service_url,
            "inventory_service": s.inventory_service_url,
            "transfer_service": s.transfer_service_url,
            "profile": s.profile,
        }

    @app.api_route(
        "/{full_path:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    )
    async def proxy(full_path: str, request: Request) -> Response:
        path = "/" + full_path
        if path.startswith("/api/internal"):
            return JSONResponse(
                status_code=404,
                content={"status": 404, "message": "internal API not exposed via gateway"},
            )
        upstream = _route_upstream(path)
        if upstream is None:
            return JSONResponse(
                status_code=404,
                content={"status": 404, "message": f"no route for {path}"},
            )
        url = f"{upstream.rstrip('/')}{path}"
        headers = {
            k: v for k, v in request.headers.items()
            if k.lower() not in ("host", "content-length")
        }
        # Гарантуємо проброс request-id вниз
        headers.setdefault(_REQUEST_ID_HEADER, request.headers.get(_REQUEST_ID_HEADER, uuid.uuid4().hex[:12]))
        body = await request.body()
        params = dict(request.query_params)
        try:
            async with httpx.AsyncClient(timeout=settings.upstream_timeout_seconds) as c:
                up = await c.request(
                    request.method, url, headers=headers, content=body, params=params
                )
        except httpx.HTTPError as exc:
            logger.warning("upstream %s unavailable: %s", url, exc)
            return JSONResponse(
                status_code=503,
                content={
                    "status": 503,
                    "code": "upstream_unavailable",
                    "message": f"Upstream {upstream} unavailable",
                    "path": path,
                },
            )
        response_headers = {
            k: v for k, v in up.headers.items()
            if k.lower() not in ("content-encoding", "transfer-encoding", "content-length", "connection")
        }
        return Response(
            content=up.content,
            status_code=up.status_code,
            headers=response_headers,
            media_type=up.headers.get("content-type"),
        )

    return app


app = create_app()
