from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models_db import PersonORM
from .base import SqlRepository


class PersonRepository(SqlRepository[PersonORM]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, PersonORM)

    def find_by_email(self, email: str) -> Optional[PersonORM]:
        return self._session.scalars(
            select(PersonORM).where(func.lower(PersonORM.email) == email.lower())
        ).first()
