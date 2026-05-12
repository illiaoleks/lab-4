"""SQLAlchemy ORM-моделі transfer-service: TransferAct + Operation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .core.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TransferActORM(Base):
    __tablename__ = "transfer_acts"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_transfer_idempotency"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Усі id — soft FK, бо сутності у різних сервісах.
    equipment_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    from_auditorium_id: Mapped[int] = mapped_column(Integer, nullable=False)
    to_auditorium_id: Mapped[int] = mapped_column(Integer, nullable=False)
    from_person_id: Mapped[int] = mapped_column(Integer, nullable=False)
    to_person_id: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="DRAFT")
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failure_reason: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class OperationORM(Base):
    __tablename__ = "operations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    equipment_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    actor_person_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    summary: Mapped[str] = mapped_column(String(512), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, index=True
    )
