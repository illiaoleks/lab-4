"""Конфігурація API Gateway з профілями."""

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
    user_service_url: str
    inventory_service_url: str
    transfer_service_url: str
    upstream_timeout_seconds: float


_DEFAULTS: dict[Profile, dict] = {
    "dev": {
        "user_service_url": "http://127.0.0.1:8101",
        "inventory_service_url": "http://127.0.0.1:8102",
        "transfer_service_url": "http://127.0.0.1:8103",
    },
    "test": {
        "user_service_url": "http://127.0.0.1:8101",
        "inventory_service_url": "http://127.0.0.1:8102",
        "transfer_service_url": "http://127.0.0.1:8103",
    },
    "prod": {
        "user_service_url": None,
        "inventory_service_url": None,
        "transfer_service_url": None,
    },
}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    profile = os.environ.get("APP_PROFILE", "dev").lower()
    if profile not in _DEFAULTS:
        raise RuntimeError(f"Unknown APP_PROFILE='{profile}'")
    d = _DEFAULTS[profile]
    u = os.environ.get("USER_SERVICE_URL") or d["user_service_url"]
    i = os.environ.get("INVENTORY_SERVICE_URL") or d["inventory_service_url"]
    t = os.environ.get("TRANSFER_SERVICE_URL") or d["transfer_service_url"]
    if not (u and i and t):
        raise RuntimeError(
            f"profile={profile}: USER_SERVICE_URL / INVENTORY_SERVICE_URL "
            "/ TRANSFER_SERVICE_URL required"
        )
    return Settings(
        app_name="api-gateway",
        app_version="4.0.0",
        profile=profile,  # type: ignore[arg-type]
        user_service_url=u,
        inventory_service_url=i,
        transfer_service_url=t,
        upstream_timeout_seconds=float(
            os.environ.get("UPSTREAM_TIMEOUT_SECONDS", 5.0)
        ),
    )
