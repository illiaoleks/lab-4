"""Health-check endpoints.

`/health/live`  — liveness: процес живий (для k8s livenessProbe);
`/health/ready` — readiness: DB-з'єднання живе (для readinessProbe);
`/health`       — короткий повний звіт (для людей).
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from ..core.config import get_settings
from ..core.db import ping_db

router = APIRouter(tags=["meta"])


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
    payload = {
        "status": "UP" if ok else "DOWN",
        "components": {"db": "UP" if ok else "DOWN"},
        "profile": s.profile,
    }
    return JSONResponse(status_code=200 if ok else 503, content=payload)


@router.get("/health")
def health() -> JSONResponse:
    s = get_settings()
    db_ok = ping_db(s.healthcheck_db_timeout_seconds)
    payload = {
        "status": "UP" if db_ok else "DEGRADED",
        "service": s.app_name,
        "version": s.app_version,
        "profile": s.profile,
        "components": {"db": {"status": "UP" if db_ok else "DOWN"}},
    }
    return JSONResponse(status_code=200 if db_ok else 503, content=payload)
