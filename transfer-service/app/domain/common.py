"""Спільні домішки доменних моделей."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, Field

# Параметри пагінації / сортування list-запитів
@dataclass(frozen=True)
class Page:
    offset: int = 0
    limit: int = 20
    order_by: Optional[str] = None
    order_dir: str = "asc"


Timestamp = Annotated[datetime, Field(description="ISO-8601 timestamp")]


class _Base(BaseModel):
    """Базова Pydantic-модель з конфігурацією для всіх DTO."""

    class Config:
        extra = "forbid"
        from_attributes = True
