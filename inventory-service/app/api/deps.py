"""FastAPI-залежності для роутерів inventory-service."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_session
from ..domain.common import Page
from ..services import AuditoriumService, EquipmentService

_settings = get_settings()


def auditorium_service(session: Session = Depends(get_session)) -> AuditoriumService:
    return AuditoriumService(session)


def equipment_service(session: Session = Depends(get_session)) -> EquipmentService:
    return EquipmentService(session)


_ORDER_BY_RE = r"^[a-zA-Z_][a-zA-Z0-9_]*$"


def page_params(
    offset: int = Query(0, ge=0),
    limit: int = Query(_settings.page_size_default, ge=1, le=_settings.page_size_max),
    order_by: Optional[str] = Query(None, max_length=64, pattern=_ORDER_BY_RE),
    order_dir: str = Query("asc", pattern=r"^(asc|desc)$"),
) -> Page:
    return Page(offset=offset, limit=limit, order_by=order_by, order_dir=order_dir)
