"""OperationService — журнал операцій."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from ..domain import OperationKind, Page
from ..models_db import OperationORM
from ..repository import OperationRepository


class OperationService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = OperationRepository(session)

    def append(
        self,
        *,
        kind: OperationKind,
        equipment_id: int,
        summary: str,
        payload: dict,
        actor_person_id: Optional[int] = None,
    ) -> OperationORM:
        entity = OperationORM(
            kind=kind.value,
            equipment_id=equipment_id,
            payload=payload,
            summary=summary,
            actor_person_id=actor_person_id,
        )
        self._repo.add(entity)
        # Журнал НЕ комітить сам — це робить orchestrator (TransferService /
        # EquipmentService), щоб усе разом було атомарне.
        return entity

    def query(
        self,
        page: Page,
        *,
        kind: Optional[OperationKind] = None,
        equipment_id: Optional[int] = None,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
    ) -> List[OperationORM]:
        return self._repo.query(
            page,
            kind=kind,
            equipment_id=equipment_id,
            since=since,
            until=until,
        )
