from __future__ import annotations

from typing import List

from sqlalchemy.orm import Session

from ..domain import AuditoriumCreate, AuditoriumUpdate, Page
from ..exceptions import ConflictError, NotFoundError
from ..models_db import AuditoriumORM
from ..repository import AuditoriumRepository


class AuditoriumService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = AuditoriumRepository(session)

    def list(self, page: Page) -> List[AuditoriumORM]:
        return self._repo.list(page)

    def get(self, auditorium_id: int) -> AuditoriumORM:
        a = self._repo.get(auditorium_id)
        if a is None:
            raise NotFoundError(f"Auditorium with id={auditorium_id} not found")
        return a

    def create(self, payload: AuditoriumCreate) -> AuditoriumORM:
        if self._repo.find_by_code(payload.code):
            raise ConflictError(
                f"Auditorium with code='{payload.code}' already exists"
            )
        entity = AuditoriumORM(
            code=payload.code,
            building=payload.building,
            floor=payload.floor,
            capacity=payload.capacity,
            type=payload.type.value,
            notes=payload.notes,
        )
        self._repo.add(entity)
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def update(self, auditorium_id: int, payload: AuditoriumUpdate) -> AuditoriumORM:
        entity = self.get(auditorium_id)
        if payload.code != entity.code:
            other = self._repo.find_by_code(payload.code)
            if other is not None and other.id != auditorium_id:
                raise ConflictError(
                    f"Auditorium with code='{payload.code}' already exists"
                )
        entity.code = payload.code
        entity.building = payload.building
        entity.floor = payload.floor
        entity.capacity = payload.capacity
        entity.type = payload.type.value
        entity.notes = payload.notes
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def delete(self, auditorium_id: int) -> None:
        from ..repository import EquipmentRepository

        entity = self.get(auditorium_id)
        if EquipmentRepository(self._session).find_by_auditorium(auditorium_id):
            raise ConflictError(
                f"Auditorium id={auditorium_id} still has equipment; "
                "move it elsewhere before deletion"
            )
        self._repo.delete(entity)
        self._session.commit()
