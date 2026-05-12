from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models_db import AuditoriumORM
from .base import SqlRepository


class AuditoriumRepository(SqlRepository[AuditoriumORM]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, AuditoriumORM)

    def find_by_code(self, code: str) -> Optional[AuditoriumORM]:
        return self._session.scalars(
            select(AuditoriumORM).where(AuditoriumORM.code == code)
        ).first()
