from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Response, status

from ..domain import (
    EquipmentCreate,
    EquipmentRead,
    EquipmentUpdate,
    LocationPatch,
    Page,
    StateChangeRequest,
)
from .deps import equipment_service, page_params

router = APIRouter(prefix="/api/equipment", tags=["equipment"])


@router.get("", response_model=List[EquipmentRead])
def list_(svc=Depends(equipment_service), page: Page = Depends(page_params)):
    return [EquipmentRead.model_validate(e) for e in svc.list(page)]


@router.get("/{equipment_id}", response_model=EquipmentRead)
def get_(equipment_id: int, svc=Depends(equipment_service)):
    return EquipmentRead.model_validate(svc.get(equipment_id))


@router.post("", response_model=EquipmentRead, status_code=status.HTTP_201_CREATED)
def create_(payload: EquipmentCreate, svc=Depends(equipment_service)):
    return EquipmentRead.model_validate(svc.create(payload))


@router.put("/{equipment_id}", response_model=EquipmentRead)
def update_(
    equipment_id: int,
    payload: EquipmentUpdate,
    svc=Depends(equipment_service),
):
    return EquipmentRead.model_validate(svc.update(equipment_id, payload))


@router.delete("/{equipment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_(equipment_id: int, svc=Depends(equipment_service)) -> Response:
    svc.delete(equipment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{equipment_id}/state-changes",
    response_model=EquipmentRead,
    status_code=status.HTTP_201_CREATED,
)
def transition_state(
    equipment_id: int,
    payload: StateChangeRequest,
    response: Response,
    svc=Depends(equipment_service),
):
    entity, journal_ok = svc.transition_state(equipment_id, payload)
    response.headers["X-Journal-Status"] = "recorded" if journal_ok else "deferred"
    return EquipmentRead.model_validate(entity)


@router.patch("/{equipment_id}/location", response_model=EquipmentRead)
def apply_location(
    equipment_id: int,
    patch: LocationPatch,
    svc=Depends(equipment_service),
):
    """Internal endpoint, який викликає transfer-service при виконанні transfer."""
    return EquipmentRead.model_validate(svc.apply_location(equipment_id, patch))
