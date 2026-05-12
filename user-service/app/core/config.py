"""Конфігурація з підтримкою профілів (`dev` / `test` / `prod`).

Профіль обирається через ENV `APP_PROFILE`. У межах профіля
застосовуються типові дефолти, які можна перевизначити окремими
змінними. Це повноцінний аналог `application-<profile>.yml`.

Дефолти:
  * dev   — SQLite-файл `./equipment-dev.db`;
  * test  — SQLite-файл `./equipment-test.db`;
  * prod  — обов'язково `DATABASE_URL` (Postgres), echo вимкнено.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal


Profile = Literal["dev", "test", "prod"]


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    profile: Profile
    database_url: str
    sql_echo: bool
    page_size_default: int
    page_size_max: int
    healthcheck_db_timeout_seconds: float


_DEFAULTS: dict[Profile, dict] = {
    "dev":  {"database_url": "sqlite:///./users-dev.db",  "sql_echo": False},
    "test": {"database_url": "sqlite:///./users-test.db", "sql_echo": False},
    "prod": {"database_url": None, "sql_echo": False},
}


def _bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.lower() in ("1", "true", "yes", "on")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    profile = os.environ.get("APP_PROFILE", "dev").lower()
    if profile not in _DEFAULTS:
        raise RuntimeError(
            f"Unknown APP_PROFILE='{profile}'. Allowed: dev|test|prod"
        )
    defaults = _DEFAULTS[profile]

    database_url = os.environ.get("DATABASE_URL") or defaults["database_url"]
    if not database_url:
        raise RuntimeError(
            f"profile={profile}: DATABASE_URL is required (no default for this profile)"
        )

    return Settings(
        app_name="user-service",
        app_version="4.0.0",
        profile=profile,  # type: ignore[arg-type]
        database_url=database_url,
        sql_echo=_bool(os.environ.get("SQL_ECHO"), defaults["sql_echo"]),
        page_size_default=int(os.environ.get("PAGE_SIZE_DEFAULT", 20)),
        page_size_max=int(os.environ.get("PAGE_SIZE_MAX", 100)),
        healthcheck_db_timeout_seconds=float(
            os.environ.get("HEALTHCHECK_DB_TIMEOUT_SECONDS", 1.0)
        ),
    )
