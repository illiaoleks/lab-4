"""Auditorium (Аудиторія) — фізичне приміщення-локація."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AuditoriumType(str, Enum):
    LECTURE_HALL = "LECTURE_HALL"
    LAB = "LAB"
    OFFICE = "OFFICE"
    STORAGE = "STORAGE"
    OTHER = "OTHER"


@dataclass
class Auditorium:
    """Доменна сутність (мутабельна в межах одного процесу)."""

    code: str
    building: str
    floor: int
    capacity: int
    type: AuditoriumType
    notes: str = ""
    id: Optional[int] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class AuditoriumBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=32)
    building: str = Field(min_length=1, max_length=128)
    floor: int = Field(ge=-5, le=100)
    capacity: int = Field(ge=0, le=10000)
    type: AuditoriumType = AuditoriumType.OTHER
    notes: str = Field(default="", max_length=2048)


class AuditoriumCreate(AuditoriumBase):
    pass


class AuditoriumUpdate(AuditoriumBase):
    pass


class AuditoriumRead(AuditoriumBase):
    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
