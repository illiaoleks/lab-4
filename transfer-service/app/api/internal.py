"""Internal endpoints — для виклику з інших мікросервісів.

POST /api/internal/operations/state-change — викликає inventory-service
після зміни стану обладнання, щоб залишити рядок у журналі операцій.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ..domain import (
    OperationKind,
    StateChangeEvent,
)
from .deps import operation_service

router = APIRouter(prefix="/api/internal", tags=["internal"])


@router.post(
    "/operations/state-change",
    status_code=status.HTTP_201_CREATED,
)
def state_change(payload: StateChangeEvent, svc=Depends(operation_service)) -> dict:
    event = svc.append(
        kind=OperationKind.STATE_CHANGE,
        equipment_id=payload.equipment_id,
        summary=f"{payload.from_state} -> {payload.to_state}",
        payload={
            "from_state": payload.from_state,
            "to_state": payload.to_state,
            "reason": payload.reason,
        },
        actor_person_id=payload.actor_person_id,
    )
    # operation_service не комітить — комітимо явно тут
    svc._session.commit()  # noqa: SLF001
    return {"id": event.id, "kind": event.kind}
