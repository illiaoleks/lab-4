"""Конфігурація inventory-service з профілями (dev/test/prod)."""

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
    transfer_service_url: str


_DEFAULTS: dict[Profile, dict] = {
    "dev": {
        "database_url": "sqlite:///./inventory-dev.db",
        "sql_echo": False,
        "user_service_url": "http://127.0.0.1:8101",
        "transfer_service_url": "http://127.0.0.1:8103",
    },
    "test": {
        "database_url": "sqlite:///./inventory-test.db",
        "sql_echo": False,
        "user_service_url": "http://127.0.0.1:8101",
        "transfer_service_url": "http://127.0.0.1:8103",
    },
    "prod": {
        "database_url": None,
        "sql_echo": False,
        "user_service_url": None,
        "transfer_service_url": None,
    },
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
            f"profile={profile}: DATABASE_URL is required"
        )
    user_service_url = (
        os.environ.get("USER_SERVICE_URL") or defaults["user_service_url"]
    )
    if not user_service_url:
        raise RuntimeError(
            f"profile={profile}: USER_SERVICE_URL is required"
        )
    transfer_service_url = (
        os.environ.get("TRANSFER_SERVICE_URL") or defaults["transfer_service_url"]
    )
    if not transfer_service_url:
        raise RuntimeError(
            f"profile={profile}: TRANSFER_SERVICE_URL is required"
        )

    return Settings(
        app_name="inventory-service",
        app_version="4.0.0",
        profile=profile,  # type: ignore[arg-type]
        database_url=database_url,
        sql_echo=_bool(os.environ.get("SQL_ECHO"), defaults["sql_echo"]),
        page_size_default=int(os.environ.get("PAGE_SIZE_DEFAULT", 20)),
        page_size_max=int(os.environ.get("PAGE_SIZE_MAX", 100)),
        healthcheck_db_timeout_seconds=float(
            os.environ.get("HEALTHCHECK_DB_TIMEOUT_SECONDS", 1.0)
        ),
        user_service_url=user_service_url,
        transfer_service_url=transfer_service_url,
    )
