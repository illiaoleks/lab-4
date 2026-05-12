"""SQLAlchemy ORM-моделі inventory-service: Equipment + Auditorium."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .core.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuditoriumORM(Base):
    __tablename__ = "auditoriums"
    __table_args__ = (UniqueConstraint("code", name="uq_auditoriums_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    building: Mapped[str] = mapped_column(String(128), nullable=False)
    floor: Mapped[int] = mapped_column(Integer, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="OTHER")
    notes: Mapped[str] = mapped_column(String(2048), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )


class EquipmentORM(Base):
    __tablename__ = "equipment"
    __table_args__ = (
        UniqueConstraint("inventory_number", name="uq_equipment_inv"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inventory_number: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="WORKING")
    serial_number: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    purchase_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    notes: Mapped[str] = mapped_column(String(2048), nullable=False, default="")
    current_auditorium_id: Mapped[int] = mapped_column(
        ForeignKey("auditoriums.id", ondelete="RESTRICT"), nullable=False
    )
    # NB: responsible_person_id — soft FK, бо Persons живуть у user-service.
    responsible_person_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
