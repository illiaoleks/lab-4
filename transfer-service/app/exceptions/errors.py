"""Ієрархія доменних винятків.

Усі помилки прикладного рівня успадковуються від `DomainError`,
що дозволяє єдиному exception-handler-у перетворювати їх на
HTTP-відповідь у форматі ``{timestamp, status, message, code, path, request_id}``.
"""

from __future__ import annotations


class DomainError(Exception):
    """Базовий клас прикладних помилок."""

    status_code: int = 400
    code: str = "domain_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code


class NotFoundError(DomainError):
    status_code = 404
    code = "not_found"


class ConflictError(DomainError):
    status_code = 409
    code = "conflict"


class ValidationError(DomainError):
    """Бізнес-валідація (на відміну від pydantic 422)."""

    status_code = 422
    code = "validation_error"


class InvariantViolation(DomainError):
    """Порушення доменного інваріанта (наприклад, заборонений перехід стану)."""

    status_code = 400
    code = "invariant_violation"


class UpstreamUnavailable(DomainError):
    """Залежний сервіс недоступний (relevant в ЛР №4+)."""

    status_code = 503
    code = "upstream_unavailable"
