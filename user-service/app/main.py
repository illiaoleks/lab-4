"""user-service — мікросервіс відповідальних осіб (Persons)."""

from __future__ import annotations

from fastapi import FastAPI

from .api import meta_router, persons_router
from .core.config import get_settings
from .core.db import init_db
from .core.logging import register_logging
from .exceptions import register_exception_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="user-service",
        version="4.0.0",
        description=(
            "Мікросервіс відповідальних осіб. Власна БД. "
            f"Профіль: {settings.profile}."
        ),
        openapi_tags=[
            {"name": "persons", "description": "Відповідальні особи"},
            {"name": "meta", "description": "Health-check"},
        ],
    )
    register_logging(app)
    init_db()
    app.include_router(meta_router)
    app.include_router(persons_router)
    register_exception_handlers(app)
    return app


app = create_app()
