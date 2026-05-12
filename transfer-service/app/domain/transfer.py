"""TransferAct (Акт передачі) — операція переміщення обладнання."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TransferStatus(str, Enum):
    DRAFT = "DRAFT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class TransferAct:
    equipment_id: int
    from_auditorium_id: int
    to_auditorium_id: int
    from_person_id: int
    to_person_id: int
    reason: str
    status: TransferStatus = TransferStatus.DRAFT
    requested_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    failure_reason: Optional[str] = None
    idempotency_key: Optional[str] = None
    id: Optional[int] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class TransferCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    equipment_id: int = Field(ge=1)
    from_auditorium_id: int = Field(ge=1)
    to_auditorium_id: int = Field(ge=1)
    from_person_id: int = Field(ge=1)
    to_person_id: int = Field(ge=1)
    reason: str = Field(min_length=1, max_length=512)
    idempotency_key: Optional[str] = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def _check_distinct_auditoriums(self) -> "TransferCreate":
        if self.from_auditorium_id == self.to_auditorium_id:
            raise ValueError("from_auditorium_id must differ from to_auditorium_id")
        return self


class TransferActRead(BaseModel):
    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int
    equipment_id: int
    from_auditorium_id: int
    to_auditorium_id: int
    from_person_id: int
    to_person_id: int
    reason: str
    status: TransferStatus
    requested_at: datetime
    completed_at: Optional[datetime] = None
    failure_reason: Optional[str] = None
    idempotency_key: Optional[str] = None
    created_at: datetime
    updated_at: datetime
