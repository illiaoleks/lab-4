"""EquipmentService — CRUD + state machine + переміщення.

У мікросервісній архітектурі персони живуть у user-service, тому
сервіс верифікує `responsible_person_id` через HTTP-виклик до
user-service. Журнал операцій (state-change) пишеться у
transfer-service через transfer-client.
"""

from __future__ import annotations

from typing import List, Tuple

from sqlalchemy.orm import Session

from ..clients import TransferClient, UserClient
from ..core.config import get_settings
from ..domain import (
    EquipmentCreate,
    EquipmentStatus,
    EquipmentUpdate,
    LocationPatch,
    Page,
    STATE_TRANSITIONS,
    StateChangeRequest,
)
from ..exceptions import (
    ConflictError,
    InvariantViolation,
    NotFoundError,
)
from ..models_db import EquipmentORM
from ..repository import AuditoriumRepository, EquipmentRepository


class EquipmentService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = EquipmentRepository(session)
        self._auditoriums = AuditoriumRepository(session)
        settings = get_settings()
        self._user_client = UserClient(settings.user_service_url)
        self._transfer_client = TransferClient(settings.transfer_service_url)

    def list(self, page: Page) -> List[EquipmentORM]:
        return self._repo.list(page)

    def get(self, equipment_id: int) -> EquipmentORM:
        e = self._repo.get(equipment_id)
        if e is None:
            raise NotFoundError(f"Equipment with id={equipment_id} not found")
        return e

    def create(self, payload: EquipmentCreate) -> EquipmentORM:
        if self._repo.find_by_inventory_number(payload.inventory_number):
            raise ConflictError(
                f"Equipment with inventory_number='{payload.inventory_number}'"
                " already exists"
            )
        if payload.serial_number and self._repo.find_by_serial(payload.serial_number):
            raise ConflictError(
                f"Equipment with serial_number='{payload.serial_number}'"
                " already exists"
            )
        if not self._auditoriums.exists(payload.current_auditorium_id):
            raise NotFoundError(
                f"Auditorium id={payload.current_auditorium_id} not found"
            )
        person = self._user_client.fetch(payload.responsible_person_id)
        if not person.active:
            raise InvariantViolation(
                f"Person id={person.id} is inactive; cannot assign equipment"
            )
        entity = EquipmentORM(
            inventory_number=payload.inventory_number,
            name=payload.name,
            type=payload.type.value,
            status=payload.status.value,
            current_auditorium_id=payload.current_auditorium_id,
            responsible_person_id=payload.responsible_person_id,
            serial_number=payload.serial_number,
            purchase_date=payload.purchase_date,
            cost=payload.cost,
            notes=payload.notes,
        )
        self._repo.add(entity)
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def update(self, equipment_id: int, payload: EquipmentUpdate) -> EquipmentORM:
        entity = self.get(equipment_id)
        if payload.inventory_number != entity.inventory_number:
            other = self._repo.find_by_inventory_number(payload.inventory_number)
            if other is not None and other.id != equipment_id:
                raise ConflictError(
                    f"Equipment inventory_number='{payload.inventory_number}'"
                    " already exists"
                )
        if payload.serial_number and payload.serial_number != entity.serial_number:
            other = self._repo.find_by_serial(payload.serial_number)
            if other is not None and other.id != equipment_id:
                raise ConflictError(
                    f"Equipment serial_number='{payload.serial_number}'"
                    " already exists"
                )
        if not self._auditoriums.exists(payload.current_auditorium_id):
            raise NotFoundError(
                f"Auditorium id={payload.current_auditorium_id} not found"
            )
        person = self._user_client.fetch(payload.responsible_person_id)
        if not person.active:
            raise InvariantViolation(f"Person id={person.id} is inactive")
        entity.inventory_number = payload.inventory_number
        entity.name = payload.name
        entity.type = payload.type.value
        entity.current_auditorium_id = payload.current_auditorium_id
        entity.responsible_person_id = payload.responsible_person_id
        entity.serial_number = payload.serial_number
        entity.purchase_date = payload.purchase_date
        entity.cost = payload.cost
        entity.notes = payload.notes
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def delete(self, equipment_id: int) -> None:
        entity = self.get(equipment_id)
        self._repo.delete(entity)
        self._session.commit()

    def transition_state(
        self, equipment_id: int, req: StateChangeRequest
    ) -> Tuple[EquipmentORM, bool]:
        e = self.get(equipment_id)
        current = EquipmentStatus(e.status)
        if req.to_state not in STATE_TRANSITIONS[current]:
            raise InvariantViolation(
                f"Transition {current.value} -> {req.to_state.value} is not allowed"
            )
        if req.by_person_id is not None:
            self._user_client.fetch(req.by_person_id)
        e.status = req.to_state.value
        self._session.commit()
        self._session.refresh(e)

        journal_ok = self._transfer_client.record_state_change(
            equipment_id=e.id,
            from_state=current.value,
            to_state=req.to_state.value,
            reason=req.reason,
            actor_person_id=req.by_person_id,
        )
        return e, journal_ok

    def apply_location(
        self, equipment_id: int, patch: LocationPatch
    ) -> EquipmentORM:
        e = self.get(equipment_id)
        if EquipmentStatus(e.status) != EquipmentStatus.WORKING:
            raise InvariantViolation(
                f"Equipment id={e.id} is not WORKING (current={e.status})"
            )
        if not self._auditoriums.exists(patch.new_auditorium_id):
            raise NotFoundError(
                f"Auditorium id={patch.new_auditorium_id} not found"
            )
        if e.current_auditorium_id == patch.new_auditorium_id:
            raise InvariantViolation(
                "Equipment is already in the target auditorium"
            )
        person = self._user_client.fetch(patch.new_responsible_person_id)
        if not person.active:
            raise InvariantViolation(f"Person id={person.id} is inactive")
        e.current_auditorium_id = patch.new_auditorium_id
        e.responsible_person_id = patch.new_responsible_person_id
        self._session.commit()
        self._session.refresh(e)
        return e
