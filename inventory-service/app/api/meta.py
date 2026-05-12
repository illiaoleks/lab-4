"""Health-check inventory-service із залежностями."""

from __future__ import annotations

import httpx
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..core.config import get_settings
from ..core.db import ping_db

router = APIRouter(tags=["meta"])


def _ping_url(url: str, timeout: float = 1.0) -> bool:
    try:
        r = httpx.get(f"{url.rstrip('/')}/health/live", timeout=timeout)
        return r.status_code == 200
    except Exception:
        return False


@router.get("/")
def root() -> dict:
    return {"docs": "/docs", "health": "/health"}


@router.get("/health/live")
def liveness() -> dict:
    s = get_settings()
    return {"status": "UP", "service": s.app_name, "version": s.app_version}


@router.get("/health/ready")
def readiness() -> JSONResponse:
    s = get_settings()
    ok = ping_db(s.healthcheck_db_timeout_seconds)
    return JSONResponse(
        status_code=200 if ok else 503,
        content={
            "status": "UP" if ok else "DOWN",
            "components": {"db": "UP" if ok else "DOWN"},
            "profile": s.profile,
        },
    )


@router.get("/health")
def health() -> JSONResponse:
    s = get_settings()
    db_ok = ping_db(s.healthcheck_db_timeout_seconds)
    user_ok = _ping_url(s.user_service_url)
    transfer_ok = _ping_url(s.transfer_service_url)
    overall = "UP" if db_ok else "DOWN"
    if db_ok and (not user_ok or not transfer_ok):
        overall = "DEGRADED"
    return JSONResponse(
        status_code=200 if db_ok else 503,
        content={
            "status": overall,
            "service": s.app_name,
            "version": s.app_version,
            "profile": s.profile,
            "components": {
                "db": {"status": "UP" if db_ok else "DOWN"},
                "user_service": {"status": "UP" if user_ok else "DOWN"},
                "transfer_service": {"status": "UP" if transfer_ok else "DOWN"},
            },
        },
    )
