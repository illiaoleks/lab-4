from __future__ import annotations

from typing import List

from sqlalchemy.orm import Session

from ..domain import Page, PersonCreate, PersonUpdate
from ..exceptions import ConflictError, NotFoundError
from ..models_db import PersonORM
from ..repository import PersonRepository


class PersonService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = PersonRepository(session)

    def list(self, page: Page) -> List[PersonORM]:
        return self._repo.list(page)

    def get(self, person_id: int) -> PersonORM:
        p = self._repo.get(person_id)
        if p is None:
            raise NotFoundError(f"Person with id={person_id} not found")
        return p

    def create(self, payload: PersonCreate) -> PersonORM:
        if self._repo.find_by_email(str(payload.email)):
            raise ConflictError(
                f"Person with email='{payload.email}' already exists"
            )
        entity = PersonORM(
            full_name=payload.full_name,
            position=payload.position,
            department=payload.department,
            email=str(payload.email),
            phone=payload.phone,
            active=payload.active,
        )
        self._repo.add(entity)
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def update(self, person_id: int, payload: PersonUpdate) -> PersonORM:
        entity = self.get(person_id)
        new_email = str(payload.email)
        if new_email.lower() != entity.email.lower():
            other = self._repo.find_by_email(new_email)
            if other is not None and other.id != person_id:
                raise ConflictError(
                    f"Person with email='{new_email}' already exists"
                )
        entity.full_name = payload.full_name
        entity.position = payload.position
        entity.department = payload.department
        entity.email = new_email
        entity.phone = payload.phone
        entity.active = payload.active
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def delete(self, person_id: int) -> None:
        # У мікросервісній архітектурі user-service не знає про обладнання.
        # Перевірку «не видаляти, якщо є посилання» виконує API Gateway
        # (або, в ідеалі, transfer-service, але цього у Lab 4 не вимагаємо).
        entity = self.get(person_id)
        self._repo.delete(entity)
        self._session.commit()
