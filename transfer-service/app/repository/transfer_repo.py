from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models_db import TransferActORM
from .base import SqlRepository


class TransferRepository(SqlRepository[TransferActORM]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, TransferActORM)

    def find_by_idempotency_key(self, key: str) -> Optional[TransferActORM]:
        return self._session.scalars(
            select(TransferActORM).where(TransferActORM.idempotency_key == key)
        ).first()

    def find_by_equipment(self, equipment_id: int) -> List[TransferActORM]:
        return list(
            self._session.scalars(
                select(TransferActORM)
                .where(TransferActORM.equipment_id == equipment_id)
                .order_by(TransferActORM.id)
            ).all()
        )
