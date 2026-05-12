from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Response, status

from ..domain import Page, PersonCreate, PersonRead, PersonUpdate
from .deps import page_params, person_service

router = APIRouter(prefix="/api/persons", tags=["persons"])


@router.get("", response_model=List[PersonRead])
def list_(svc=Depends(person_service), page: Page = Depends(page_params)):
    return [PersonRead.model_validate(p) for p in svc.list(page)]


@router.get("/{person_id}", response_model=PersonRead)
def get_(person_id: int, svc=Depends(person_service)):
    return PersonRead.model_validate(svc.get(person_id))


@router.post("", response_model=PersonRead, status_code=status.HTTP_201_CREATED)
def create_(payload: PersonCreate, svc=Depends(person_service)):
    return PersonRead.model_validate(svc.create(payload))


@router.put("/{person_id}", response_model=PersonRead)
def update_(person_id: int, payload: PersonUpdate, svc=Depends(person_service)):
    return PersonRead.model_validate(svc.update(person_id, payload))


@router.delete("/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_(person_id: int, svc=Depends(person_service)) -> Response:
    svc.delete(person_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
