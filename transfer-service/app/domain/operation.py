"""OperationEvent — рядок журналу операцій.

Об’єднує два типи подій:
  * TRANSFER       — успішна (чи ні) передача обладнання;
  * STATE_CHANGE   — зміна стану обладнання.

Журнал — append-only; кожна нова бізнес-дія додає рядок.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict


class OperationKind(str, Enum):
    TRANSFER = "TRANSFER"
    STATE_CHANGE = "STATE_CHANGE"


@dataclass
class OperationEvent:
    kind: OperationKind
    equipment_id: int
    payload: dict
    summary: str
    actor_person_id: Optional[int] = None
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    id: Optional[int] = None


class OperationRead(BaseModel):
    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int
    kind: OperationKind
    equipment_id: int
    actor_person_id: Optional[int] = None
    summary: str
    payload: dict
    occurred_at: datetime
