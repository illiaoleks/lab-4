"""Конфігурація transfer-service з профілями."""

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
    user_service_url: str
    inventory_service_url: str


_DEFAULTS: dict[Profile, dict] = {
    "dev": {
        "database_url": "sqlite:///./transfer-dev.db",
        "sql_echo": False,
        "user_service_url": "http://127.0.0.1:8101",
        "inventory_service_url": "http://127.0.0.1:8102",
    },
    "test": {
        "database_url": "sqlite:///./transfer-test.db",
        "sql_echo": False,
        "user_service_url": "http://127.0.0.1:8101",
        "inventory_service_url": "http://127.0.0.1:8102",
    },
    "prod": {
        "database_url": None,
        "sql_echo": False,
        "user_service_url": None,
        "inventory_service_url": None,
    },
}


def _bool(v: str | None, default: bool) -> bool:
    if v is None:
        return default
    return v.lower() in ("1", "true", "yes", "on")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    profile = os.environ.get("APP_PROFILE", "dev").lower()
    if profile not in _DEFAULTS:
        raise RuntimeError(f"Unknown APP_PROFILE='{profile}'")
    d = _DEFAULTS[profile]
    database_url = os.environ.get("DATABASE_URL") or d["database_url"]
    user_url = os.environ.get("USER_SERVICE_URL") or d["user_service_url"]
    inv_url = os.environ.get("INVENTORY_SERVICE_URL") or d["inventory_service_url"]
    if not database_url:
        raise RuntimeError(f"profile={profile}: DATABASE_URL required")
    if not user_url or not inv_url:
        raise RuntimeError(
            f"profile={profile}: USER_SERVICE_URL & INVENTORY_SERVICE_URL required"
        )
    return Settings(
        app_name="transfer-service",
        app_version="4.0.0",
        profile=profile,  # type: ignore[arg-type]
        database_url=database_url,
        sql_echo=_bool(os.environ.get("SQL_ECHO"), d["sql_echo"]),
        page_size_default=int(os.environ.get("PAGE_SIZE_DEFAULT", 20)),
        page_size_max=int(os.environ.get("PAGE_SIZE_MAX", 100)),
        healthcheck_db_timeout_seconds=float(
            os.environ.get("HEALTHCHECK_DB_TIMEOUT_SECONDS", 1.0)
        ),
        user_service_url=user_url,
        inventory_service_url=inv_url,
    )
