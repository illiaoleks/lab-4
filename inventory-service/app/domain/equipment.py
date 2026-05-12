"""Equipment (Обладнання) — фізична одиниця техніки.

Має життєвий цикл стану та поточну локацію (auditorium) + поточну
відповідальну особу. Стан-машина задана набором допустимих
переходів STATE_TRANSITIONS.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Dict, Optional, Set

from pydantic import BaseModel, ConfigDict, Field


class EquipmentType(str, Enum):
    PROJECTOR = "PROJECTOR"
    COMPUTER = "COMPUTER"
    MICROSCOPE = "MICROSCOPE"
    BOARD = "BOARD"
    FURNITURE = "FURNITURE"
    MEASURING_DEVICE = "MEASURING_DEVICE"
    OTHER = "OTHER"


class EquipmentStatus(str, Enum):
    WORKING = "WORKING"
    BROKEN = "BROKEN"
    IN_REPAIR = "IN_REPAIR"
    DECOMMISSIONED = "DECOMMISSIONED"


# Допустимі переходи стану обладнання (state machine).
STATE_TRANSITIONS: Dict[EquipmentStatus, Set[EquipmentStatus]] = {
    EquipmentStatus.WORKING: {
        EquipmentStatus.BROKEN,
        EquipmentStatus.IN_REPAIR,
        EquipmentStatus.DECOMMISSIONED,
    },
    EquipmentStatus.BROKEN: {
        EquipmentStatus.IN_REPAIR,
        EquipmentStatus.DECOMMISSIONED,
    },
    EquipmentStatus.IN_REPAIR: {
        EquipmentStatus.WORKING,
        EquipmentStatus.BROKEN,
        EquipmentStatus.DECOMMISSIONED,
    },
    EquipmentStatus.DECOMMISSIONED: set(),  # термінальний
}


@dataclass
class Equipment:
    inventory_number: str
    name: str
    type: EquipmentType
    current_auditorium_id: int
    responsible_person_id: int
    status: EquipmentStatus = EquipmentStatus.WORKING
    serial_number: Optional[str] = None
    purchase_date: Optional[date] = None
    cost: Optional[Decimal] = None
    notes: str = ""
    id: Optional[int] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class EquipmentBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inventory_number: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=128)
    type: EquipmentType
    status: EquipmentStatus = EquipmentStatus.WORKING
    current_auditorium_id: int = Field(ge=1)
    responsible_person_id: int = Field(ge=1)
    serial_number: Optional[str] = Field(default=None, max_length=64)
    purchase_date: Optional[date] = None
    cost: Optional[Decimal] = Field(default=None, ge=0)
    notes: str = Field(default="", max_length=2048)


class EquipmentCreate(EquipmentBase):
    pass


class EquipmentUpdate(EquipmentBase):
    """PUT-payload — повне оновлення (крім ID, timestamps, status).

    Зміна `status` все одно проходить лише через state-change endpoint,
    тому тут вона приймається, але буде проігнорована сервісом."""


class EquipmentRead(EquipmentBase):
    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class LocationPatch(BaseModel):
    """Тіло PATCH /api/equipment/{id}/location — внутрішня операція,
    яку викликає transfer-service у ЛР №4+."""

    model_config = ConfigDict(extra="forbid")

    new_auditorium_id: int = Field(ge=1)
    new_responsible_person_id: int = Field(ge=1)
    transfer_id: Optional[int] = Field(default=None, ge=1)


class StateChangeRequest(BaseModel):
    """Тіло POST /api/equipment/{id}/state-changes — зміна стану."""

    model_config = ConfigDict(extra="forbid")

    to_state: EquipmentStatus
    reason: str = Field(min_length=1, max_length=512)
    by_person_id: Optional[int] = Field(default=None, ge=1)
