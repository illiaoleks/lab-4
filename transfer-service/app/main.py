"""transfer-service — TransferAct + OperationEvent (журнал)."""

from __future__ import annotations

from fastapi import FastAPI

from .api import (
    internal_router,
    meta_router,
    operations_router,
    transfers_router,
)
from .core.config import get_settings
from .core.db import init_db
from .core.logging import register_logging
from .exceptions import register_exception_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="transfer-service",
        version="4.0.0",
        description=(
            "Мікросервіс актів передачі та журналу операцій. "
            "Викликає inventory-service та user-service. "
            f"Профіль: {settings.profile}."
        ),
        openapi_tags=[
            {"name": "transfers", "description": "Акти передачі"},
            {"name": "operations", "description": "Журнал операцій"},
            {"name": "internal", "description": "Внутрішні endpoint-и"},
            {"name": "meta", "description": "Health-check"},
        ],
    )
    register_logging(app)
    init_db()
    app.include_router(meta_router)
    app.include_router(transfers_router)
    app.include_router(operations_router)
    app.include_router(internal_router)
    register_exception_handlers(app)
    return app


app = create_app()
