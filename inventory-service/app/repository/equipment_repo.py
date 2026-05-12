from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models_db import EquipmentORM
from .base import SqlRepository


class EquipmentRepository(SqlRepository[EquipmentORM]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, EquipmentORM)

    def find_by_inventory_number(self, inv: str) -> Optional[EquipmentORM]:
        return self._session.scalars(
            select(EquipmentORM).where(EquipmentORM.inventory_number == inv)
        ).first()

    def find_by_serial(self, serial: str) -> Optional[EquipmentORM]:
        return self._session.scalars(
            select(EquipmentORM).where(EquipmentORM.serial_number == serial)
        ).first()

    def find_by_auditorium(self, auditorium_id: int) -> List[EquipmentORM]:
        return list(
            self._session.scalars(
                select(EquipmentORM).where(
                    EquipmentORM.current_auditorium_id == auditorium_id
                )
            ).all()
        )

    def find_by_person(self, person_id: int) -> List[EquipmentORM]:
        return list(
            self._session.scalars(
                select(EquipmentORM).where(
                    EquipmentORM.responsible_person_id == person_id
                )
            ).all()
        )
