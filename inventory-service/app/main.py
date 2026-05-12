"""inventory-service — Equipment + Auditorium."""

from __future__ import annotations

from fastapi import FastAPI

from .api import auditoriums_router, equipment_router, meta_router
from .core.config import get_settings
from .core.db import init_db
from .core.logging import register_logging
from .exceptions import register_exception_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="inventory-service",
        version="4.0.0",
        description=(
            "Мікросервіс обліку обладнання та аудиторій. "
            "Викликає user-service (валідація persons) та "
            "transfer-service (журнал state-changes). "
            f"Профіль: {settings.profile}."
        ),
        openapi_tags=[
            {"name": "equipment", "description": "Облік обладнання"},
            {"name": "auditoriums", "description": "Аудиторії"},
            {"name": "meta", "description": "Health-check"},
        ],
    )
    register_logging(app)
    init_db()
    app.include_router(meta_router)
    app.include_router(auditoriums_router)
    app.include_router(equipment_router)
    register_exception_handlers(app)
    return app


app = create_app()
