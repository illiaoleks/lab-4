from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from ..domain import OperationKind, OperationRead, Page
from .deps import operation_service, page_params

router = APIRouter(prefix="/api/operations", tags=["operations"])


@router.get("", response_model=List[OperationRead])
def list_(
    svc=Depends(operation_service),
    page: Page = Depends(page_params),
    kind: Optional[OperationKind] = Query(None),
    equipment_id: Optional[int] = Query(None, ge=1),
    since: Optional[datetime] = Query(None),
    until: Optional[datetime] = Query(None),
):
    items = svc.query(
        page,
        kind=kind,
        equipment_id=equipment_id,
        since=since,
        until=until,
    )
    return [OperationRead.model_validate(e) for e in items]
