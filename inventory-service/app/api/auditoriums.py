from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Response, status

from ..domain import (
    AuditoriumCreate,
    AuditoriumRead,
    AuditoriumUpdate,
    EquipmentRead,
    Page,
)
from .deps import (
    auditorium_service,
    equipment_service,
    page_params,
)

router = APIRouter(prefix="/api/auditoriums", tags=["auditoriums"])


@router.get("", response_model=List[AuditoriumRead])
def list_(svc=Depends(auditorium_service), page: Page = Depends(page_params)):
    return [AuditoriumRead.model_validate(a) for a in svc.list(page)]


@router.get("/{auditorium_id}", response_model=AuditoriumRead)
def get_(auditorium_id: int, svc=Depends(auditorium_service)):
    return AuditoriumRead.model_validate(svc.get(auditorium_id))


@router.post("", response_model=AuditoriumRead, status_code=status.HTTP_201_CREATED)
def create_(payload: AuditoriumCreate, svc=Depends(auditorium_service)):
    return AuditoriumRead.model_validate(svc.create(payload))


@router.put("/{auditorium_id}", response_model=AuditoriumRead)
def update_(
    auditorium_id: int,
    payload: AuditoriumUpdate,
    svc=Depends(auditorium_service),
):
    return AuditoriumRead.model_validate(svc.update(auditorium_id, payload))


@router.delete("/{auditorium_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_(auditorium_id: int, svc=Depends(auditorium_service)) -> Response:
    svc.delete(auditorium_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{auditorium_id}/equipment", response_model=List[EquipmentRead])
def equipment_in(
    auditorium_id: int,
    auditoriums=Depends(auditorium_service),
    equipment=Depends(equipment_service),
) -> List[EquipmentRead]:
    auditoriums.get(auditorium_id)
    items = equipment._repo.find_by_auditorium(auditorium_id)  # noqa: SLF001
    return [EquipmentRead.model_validate(e) for e in items]
