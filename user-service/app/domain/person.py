"""ResponsiblePerson — співробітник, що відповідає за обладнання."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


@dataclass
class ResponsiblePerson:
    full_name: str
    position: str
    department: str
    email: str
    phone: str = ""
    active: bool = True
    id: Optional[int] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class PersonBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=128)
    position: str = Field(min_length=1, max_length=128)
    department: str = Field(min_length=1, max_length=128)
    email: EmailStr
    phone: str = Field(default="", max_length=32)
    active: bool = True


class PersonCreate(PersonBase):
    pass


class PersonUpdate(PersonBase):
    pass


class PersonRead(PersonBase):
    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
