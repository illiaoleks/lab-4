"""Допоміжний view-DTO для відповіді inventory-service.

Equipment живе в inventory-service. Тут — лише структура, у яку ми
десеріалізуємо JSON-відповідь GET /api/equipment/{id}, плюс enum.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel, ConfigDict


class EquipmentStatus(str, Enum):
    WORKING = "WORKING"
    BROKEN = "BROKEN"
    IN_REPAIR = "IN_REPAIR"
    DECOMMISSIONED = "DECOMMISSIONED"


@dataclass(frozen=True)
class EquipmentSnapshot:
    id: int
    status: str
    current_auditorium_id: int
    responsible_person_id: int


class StateChangeEvent(BaseModel):
    """Тіло POST /api/internal/operations/state-change від inventory-service."""

    model_config = ConfigDict(extra="forbid")

    equipment_id: int
    from_state: str
    to_state: str
    reason: str
    actor_person_id: int | None = None
