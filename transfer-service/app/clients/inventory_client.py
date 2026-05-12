"""HTTP-клієнт до inventory-service.

Використовується TransferService під час виконання акта передачі:
  * `get_equipment` — отримати поточний стан + локацію;
  * `apply_location` — атомарно змінити локацію (idempotent щодо
    того ж transfer_id).
"""

from __future__ import annotations

import httpx

from ..core.logging import current_request_id
from ..domain import EquipmentSnapshot
from ..exceptions import (
    DomainError,
    InvariantViolation,
    NotFoundError,
    UpstreamUnavailable,
)


class InventoryClient:
    def __init__(self, base_url: str, timeout_seconds: float = 3.0) -> None:
        self._base = base_url.rstrip("/")
        self._timeout = timeout_seconds

    def _headers(self) -> dict:
        return {"X-Request-Id": current_request_id()}

    def get_equipment(self, equipment_id: int) -> EquipmentSnapshot:
        url = f"{self._base}/api/equipment/{equipment_id}"
        try:
            with httpx.Client(timeout=self._timeout) as client:
                r = client.get(url, headers=self._headers())
        except httpx.HTTPError as exc:
            raise UpstreamUnavailable(f"inventory-service unavailable: {exc!s}")
        if r.status_code == 404:
            raise NotFoundError(f"Equipment with id={equipment_id} not found")
        if r.status_code >= 500:
            raise UpstreamUnavailable(f"inventory-service returned {r.status_code}")
        if r.status_code != 200:
            raise UpstreamUnavailable(
                f"inventory-service unexpected status {r.status_code}: {r.text[:200]}"
            )
        body = r.json()
        return EquipmentSnapshot(
            id=body["id"],
            status=body["status"],
            current_auditorium_id=body["current_auditorium_id"],
            responsible_person_id=body["responsible_person_id"],
        )

    def apply_location(
        self,
        equipment_id: int,
        *,
        new_auditorium_id: int,
        new_responsible_person_id: int,
        transfer_id: int | None,
    ) -> None:
        url = f"{self._base}/api/equipment/{equipment_id}/location"
        body = {
            "new_auditorium_id": new_auditorium_id,
            "new_responsible_person_id": new_responsible_person_id,
            "transfer_id": transfer_id,
        }
        try:
            with httpx.Client(timeout=self._timeout) as client:
                r = client.patch(url, json=body, headers=self._headers())
        except httpx.HTTPError as exc:
            raise UpstreamUnavailable(f"inventory-service unavailable: {exc!s}")
        if r.status_code == 200:
            return
        if r.status_code == 404:
            raise NotFoundError(r.json().get("message", "Equipment not found"))
        if r.status_code == 400:
            raise InvariantViolation(
                r.json().get("message", "Invariant violation in inventory-service")
            )
        if r.status_code >= 500:
            raise UpstreamUnavailable(
                f"inventory-service returned {r.status_code}: {r.text[:200]}"
            )
        raise DomainError(
            f"inventory-service apply_location unexpected status {r.status_code}: "
            f"{r.text[:200]}"
        )
