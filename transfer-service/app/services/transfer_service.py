"""TransferService — оркестрація переміщення обладнання у мікросервісах."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List

from sqlalchemy.orm import Session

from ..clients import InventoryClient, UserClient
from ..core.config import get_settings
from ..domain import (
    OperationKind,
    Page,
    TransferCreate,
    TransferStatus,
)
from ..exceptions import (
    DomainError,
    InvariantViolation,
    NotFoundError,
)
from ..models_db import TransferActORM
from ..repository import TransferRepository
from .operation_service import OperationService


class TransferService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = TransferRepository(session)
        self._operations = OperationService(session)
        s = get_settings()
        self._inv = InventoryClient(s.inventory_service_url)
        self._users = UserClient(s.user_service_url)

    def list(self, page: Page) -> List[TransferActORM]:
        return self._repo.list(page)

    def get(self, transfer_id: int) -> TransferActORM:
        t = self._repo.get(transfer_id)
        if t is None:
            raise NotFoundError(f"Transfer with id={transfer_id} not found")
        return t

    def list_by_equipment(self, equipment_id: int) -> List[TransferActORM]:
        return self._repo.find_by_equipment(equipment_id)

    def execute(self, payload: TransferCreate) -> TransferActORM:
        if payload.idempotency_key:
            existing = self._repo.find_by_idempotency_key(payload.idempotency_key)
            if existing is not None:
                return existing

        # Cross-service pre-validation
        equipment = self._inv.get_equipment(payload.equipment_id)
        if equipment.status != "WORKING":
            raise InvariantViolation(
                f"Equipment id={equipment.id} is not WORKING (current={equipment.status})"
            )
        if equipment.current_auditorium_id != payload.from_auditorium_id:
            raise DomainError(
                f"Equipment id={equipment.id} is currently in auditorium "
                f"{equipment.current_auditorium_id}, not {payload.from_auditorium_id}"
            )
        if equipment.responsible_person_id != payload.from_person_id:
            raise DomainError(
                f"Equipment id={equipment.id} is currently assigned to person "
                f"{equipment.responsible_person_id}, not {payload.from_person_id}"
            )
        self._users.fetch(payload.from_person_id)
        to_person = self._users.fetch(payload.to_person_id)
        if not to_person.active:
            raise InvariantViolation(
                f"Person id={to_person.id} is inactive; cannot accept equipment"
            )

        act = TransferActORM(
            equipment_id=payload.equipment_id,
            from_auditorium_id=payload.from_auditorium_id,
            to_auditorium_id=payload.to_auditorium_id,
            from_person_id=payload.from_person_id,
            to_person_id=payload.to_person_id,
            reason=payload.reason,
            status=TransferStatus.DRAFT.value,
            idempotency_key=payload.idempotency_key,
        )
        self._repo.add(act)
        self._session.commit()
        self._session.refresh(act)

        try:
            self._inv.apply_location(
                payload.equipment_id,
                new_auditorium_id=payload.to_auditorium_id,
                new_responsible_person_id=payload.to_person_id,
                transfer_id=act.id,
            )
        except DomainError as exc:
            now = datetime.now(timezone.utc)
            act.status = TransferStatus.FAILED.value
            act.failure_reason = str(exc)
            act.completed_at = now
            self._operations.append(
                kind=OperationKind.TRANSFER,
                equipment_id=payload.equipment_id,
                summary=f"Transfer FAILED: equipment={payload.equipment_id}: {exc}",
                payload={
                    "transfer_id": act.id,
                    "status": TransferStatus.FAILED.value,
                    "from_auditorium_id": payload.from_auditorium_id,
                    "to_auditorium_id": payload.to_auditorium_id,
                    "from_person_id": payload.from_person_id,
                    "to_person_id": payload.to_person_id,
                    "reason": payload.reason,
                    "failure": str(exc),
                },
                actor_person_id=payload.from_person_id,
            )
            self._session.commit()
            raise

        now = datetime.now(timezone.utc)
        act.status = TransferStatus.COMPLETED.value
        act.completed_at = now
        self._operations.append(
            kind=OperationKind.TRANSFER,
            equipment_id=payload.equipment_id,
            summary=(
                f"Transfer COMPLETED: equipment={payload.equipment_id} "
                f"{payload.from_auditorium_id} -> {payload.to_auditorium_id}"
            ),
            payload={
                "transfer_id": act.id,
                "status": TransferStatus.COMPLETED.value,
                "from_auditorium_id": payload.from_auditorium_id,
                "to_auditorium_id": payload.to_auditorium_id,
                "from_person_id": payload.from_person_id,
                "to_person_id": payload.to_person_id,
                "reason": payload.reason,
            },
            actor_person_id=payload.from_person_id,
        )
        self._session.commit()
        self._session.refresh(act)
        return act
