"""HTTP-клієнт до transfer-service для запису state-change у журнал.

Best-effort: якщо transfer-service недоступний, state-change у
inventory-service все одно завершується успішно, але запис у журнал
буде пропущено — це фіксується у логи + повертається у заголовку
відповіді `X-Journal-Status: deferred`.

Така стратегія — приклад вибору **availability over consistency**
у термінах CAP, що відповідає Lab-вимогам "демонстрація
відмовостійкості".
"""

from __future__ import annotations

import logging

import httpx

from ..core.logging import current_request_id

logger = logging.getLogger("app.clients.transfer")


class TransferClient:
    def __init__(self, base_url: str, timeout_seconds: float = 2.0) -> None:
        self._base = base_url.rstrip("/")
        self._timeout = timeout_seconds

    def record_state_change(
        self,
        *,
        equipment_id: int,
        from_state: str,
        to_state: str,
        reason: str,
        actor_person_id: int | None = None,
    ) -> bool:
        """Повертає True якщо запис у журнал успішний, інакше False."""
        url = f"{self._base}/api/internal/operations/state-change"
        body = {
            "equipment_id": equipment_id,
            "from_state": from_state,
            "to_state": to_state,
            "reason": reason,
            "actor_person_id": actor_person_id,
        }
        headers = {"X-Request-Id": current_request_id()}
        try:
            with httpx.Client(timeout=self._timeout) as client:
                r = client.post(url, json=body, headers=headers)
        except httpx.HTTPError as exc:
            logger.warning(
                "transfer-service unavailable for state-change log: %s", exc
            )
            return False
        if r.status_code >= 400:
            logger.warning(
                "transfer-service returned %s for state-change log: %s",
                r.status_code,
                r.text[:200],
            )
            return False
        return True
