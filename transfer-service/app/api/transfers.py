from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, status

from ..domain import Page, TransferActRead, TransferCreate
from .deps import page_params, transfer_service

router = APIRouter(prefix="/api/transfers", tags=["transfers"])


@router.get("", response_model=List[TransferActRead])
def list_(svc=Depends(transfer_service), page: Page = Depends(page_params)):
    return [TransferActRead.model_validate(t) for t in svc.list(page)]


@router.get("/{transfer_id}", response_model=TransferActRead)
def get_(transfer_id: int, svc=Depends(transfer_service)):
    return TransferActRead.model_validate(svc.get(transfer_id))


@router.post("", response_model=TransferActRead, status_code=status.HTTP_201_CREATED)
def create_(payload: TransferCreate, svc=Depends(transfer_service)):
    return TransferActRead.model_validate(svc.execute(payload))


@router.get("/by-equipment/{equipment_id}", response_model=List[TransferActRead])
def by_equipment(equipment_id: int, svc=Depends(transfer_service)):
    return [TransferActRead.model_validate(t) for t in svc.list_by_equipment(equipment_id)]
