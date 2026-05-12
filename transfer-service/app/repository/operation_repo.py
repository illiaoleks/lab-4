from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain import OperationKind
from ..domain.common import Page
from ..models_db import OperationORM
from .base import SqlRepository


class OperationRepository(SqlRepository[OperationORM]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, OperationORM)

    def query(
        self,
        page: Page,
        *,
        kind: Optional[OperationKind] = None,
        equipment_id: Optional[int] = None,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
    ) -> List[OperationORM]:
        stmt = select(OperationORM)
        if kind is not None:
            stmt = stmt.where(OperationORM.kind == kind.value)
        if equipment_id is not None:
            stmt = stmt.where(OperationORM.equipment_id == equipment_id)
        if since is not None:
            stmt = stmt.where(OperationORM.occurred_at >= since)
        if until is not None:
            stmt = stmt.where(OperationORM.occurred_at <= until)

        order_by = page.order_by or "occurred_at"
        col = getattr(OperationORM, order_by, OperationORM.occurred_at)
        stmt = stmt.order_by(
            col.asc() if page.order_dir == "asc" else col.desc()
        )
        stmt = stmt.offset(page.offset).limit(page.limit)
        return list(self._session.scalars(stmt).all())
