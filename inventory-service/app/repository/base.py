"""Базовий SQL-репозиторій з пагінацією та сортуванням."""

from __future__ import annotations

from typing import Generic, List, Optional, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..domain.common import Page

T = TypeVar("T")


class SqlRepository(Generic[T]):
    def __init__(self, session: Session, model: Type[T]) -> None:
        self._session = session
        self._model = model

    @property
    def session(self) -> Session:
        return self._session

    def get(self, entity_id: int) -> Optional[T]:
        return self._session.get(self._model, entity_id)

    def exists(self, entity_id: int) -> bool:
        return self.get(entity_id) is not None

    def list(self, page: Page) -> List[T]:
        stmt = select(self._model)
        if page.order_by:
            col = getattr(self._model, page.order_by, None)
            if col is not None:
                stmt = stmt.order_by(
                    col.desc() if page.order_dir == "desc" else col.asc()
                )
        stmt = stmt.offset(page.offset).limit(page.limit)
        return list(self._session.scalars(stmt).all())

    def add(self, entity: T) -> T:
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: T) -> None:
        self._session.delete(entity)
        self._session.flush()
