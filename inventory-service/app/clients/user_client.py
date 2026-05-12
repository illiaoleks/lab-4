"""HTTP-клієнт до user-service.

inventory-service зчитує дані Person через user-service під час
створення/оновлення Equipment, щоб перевірити, що особа існує та
активна. При недоступності user-service кидає UpstreamUnavailable
(503) — graceful degradation.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from ..core.logging import current_request_id
from ..exceptions import NotFoundError, UpstreamUnavailable


@dataclass(frozen=True)
class PersonInfo:
    id: int
    full_name: str
    email: str
    active: bool


class UserClient:
    def __init__(self, base_url: str, timeout_seconds: float = 3.0) -> None:
        self._base = base_url.rstrip("/")
        self._timeout = timeout_seconds

    def fetch(self, person_id: int) -> PersonInfo:
        url = f"{self._base}/api/persons/{person_id}"
        headers = {"X-Request-Id": current_request_id()}
        try:
            with httpx.Client(timeout=self._timeout) as client:
                r = client.get(url, headers=headers)
        except httpx.HTTPError as exc:
            raise UpstreamUnavailable(f"user-service unavailable: {exc!s}")
        if r.status_code == 404:
            raise NotFoundError(f"Person with id={person_id} not found")
        if r.status_code >= 500:
            raise UpstreamUnavailable(f"user-service returned {r.status_code}")
        if r.status_code != 200:
            raise UpstreamUnavailable(
                f"user-service unexpected status {r.status_code}: {r.text[:200]}"
            )
        body = r.json()
        return PersonInfo(
            id=body["id"],
            full_name=body["full_name"],
            email=body["email"],
            active=body.get("active", True),
        )
