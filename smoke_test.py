"""Smoke-тест ЛР №4: 3 мікросервіси + API Gateway.

Запускає user-service (8101), inventory-service (8102),
transfer-service (8103), api-gateway (8100). Виконує сценарії
крізь Gateway:
  - CRUD трьох доменних сутностей;
  - transfer (cross-service оркестрація);
  - state-change (inventory → transfer для журналу);
  - агрегований health;
  - демонстрація відмовостійкості: вимикання transfer-service не
    блокує state-change у inventory-service (X-Journal-Status=deferred);
    вимикання inventory-service призводить до 503 на /api/transfers
    та DEGRADED у /health.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

import httpx


GATEWAY = "http://127.0.0.1:8100"
USER_URL = "http://127.0.0.1:8101"
INVENTORY_URL = "http://127.0.0.1:8102"
TRANSFER_URL = "http://127.0.0.1:8103"


def _ok(msg: str) -> None:
    print(f"  [PASS] {msg}")


def _assert(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def _wait(url: str, timeout: float = 30.0, name: str = "") -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{url}/health/live", timeout=1.0)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"{name or url}: not up")


def _start(service_dir: Path, port: int, env_extra: dict | None = None) -> subprocess.Popen:
    env = {**os.environ, "PYTHONPATH": str(service_dir), "APP_PROFILE": "test"}
    if env_extra:
        env.update(env_extra)
    return subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "app.main:app",
            "--host", "127.0.0.1", "--port", str(port),
            "--log-level", "warning",
        ],
        cwd=str(service_dir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def _stop(proc: subprocess.Popen, name: str = "") -> None:
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGINT)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def scenario() -> tuple[int, int, int, int, int]:
    # Через Gateway
    aud = httpx.post(f"{GATEWAY}/api/auditoriums", json={
        "code": "303", "building": "ГК", "floor": 3, "capacity": 30, "type": "LECTURE_HALL"})
    _assert(aud.status_code == 201, aud.text)
    aud_id = aud.json()["id"]
    aud2 = httpx.post(f"{GATEWAY}/api/auditoriums", json={
        "code": "Lab-12", "building": "ЛК", "floor": 1, "capacity": 16, "type": "LAB"})
    aud2_id = aud2.json()["id"]
    _ok(f"gateway → inventory-service: POST auditoriums x2 → {aud_id},{aud2_id}")

    p = httpx.post(f"{GATEWAY}/api/persons", json={
        "full_name": "Петренко І.", "position": "Доцент", "department": "ПЗ",
        "email": "petrenko@lpnu.ua"})
    _assert(p.status_code == 201, p.text)
    p_id = p.json()["id"]
    p2 = httpx.post(f"{GATEWAY}/api/persons", json={
        "full_name": "Іваненко О.", "position": "Лаборант", "department": "ПЗ",
        "email": "ivan@lpnu.ua"})
    p2_id = p2.json()["id"]
    _ok(f"gateway → user-service: POST persons x2 → {p_id},{p2_id}")

    eq = httpx.post(f"{GATEWAY}/api/equipment", json={
        "inventory_number": "EQ-001", "name": "Проєктор Epson", "type": "PROJECTOR",
        "current_auditorium_id": aud_id, "responsible_person_id": p_id,
        "cost": "15999.99"})
    _assert(eq.status_code == 201, eq.text)
    eq_id = eq.json()["id"]
    _ok(f"gateway → inventory-service: POST equipment → {eq_id} "
        "(inventory-service зверталось до user-service)")

    # Equipment з неіснуючою person → 404 (cross-service)
    bad = httpx.post(f"{GATEWAY}/api/equipment", json={
        "inventory_number": "EQ-X", "name": "X", "type": "OTHER",
        "current_auditorium_id": aud_id, "responsible_person_id": 99999})
    _assert(bad.status_code == 404, bad.text)
    _ok("cross-service: equipment з неіснуючою person → 404")

    # State machine + журнал
    r = httpx.post(
        f"{GATEWAY}/api/equipment/{eq_id}/state-changes",
        json={"to_state": "BROKEN", "reason": "лампа"},
    )
    _assert(r.status_code == 201 and r.json()["status"] == "BROKEN", r.text)
    _assert(r.headers.get("X-Journal-Status") == "recorded", r.headers)
    _ok("state-change → BROKEN, X-Journal-Status=recorded")

    # Журнал у transfer-service
    ops = httpx.get(f"{GATEWAY}/api/operations", params={"limit": 50}).json()
    _assert(any(o["kind"] == "STATE_CHANGE" for o in ops), ops)
    _ok("transfer-service зафіксував STATE_CHANGE через internal endpoint")

    # Повертаємо у WORKING
    httpx.post(f"{GATEWAY}/api/equipment/{eq_id}/state-changes",
               json={"to_state": "IN_REPAIR", "reason": "remont"})
    httpx.post(f"{GATEWAY}/api/equipment/{eq_id}/state-changes",
               json={"to_state": "WORKING", "reason": "ok"})

    # Transfer (cross-service оркестрація)
    key = uuid.uuid4().hex
    body = {
        "equipment_id": eq_id, "from_auditorium_id": aud_id,
        "to_auditorium_id": aud2_id, "from_person_id": p_id, "to_person_id": p2_id,
        "reason": "лабораторна робота", "idempotency_key": key,
    }
    r = httpx.post(f"{GATEWAY}/api/transfers", json=body)
    _assert(r.status_code == 201 and r.json()["status"] == "COMPLETED", r.text)
    _ok("transfer COMPLETED через gateway "
        "(transfer-service оркеструє inventory + user)")

    r2 = httpx.post(f"{GATEWAY}/api/transfers", json=body)
    _assert(r2.status_code == 201 and r2.json()["id"] == r.json()["id"], r2.text)
    _ok("idempotency: повторний POST → той самий transfer.id")

    # Equipment атомарно змінив локацію
    eq_now = httpx.get(f"{GATEWAY}/api/equipment/{eq_id}").json()
    _assert(eq_now["current_auditorium_id"] == aud2_id, eq_now)
    _assert(eq_now["responsible_person_id"] == p2_id, eq_now)
    _ok("equipment.current_auditorium_id оновлено крізь inventory-service")

    # Health агрегований
    h = httpx.get(f"{GATEWAY}/health").json()
    _assert(h["status"] == "UP", h)
    _assert(set(h["components"].keys()) == {"user_service", "inventory_service", "transfer_service"}, h)
    _ok("gateway /health агрегує UP трьох сервісів")

    return aud_id, aud2_id, p_id, p2_id, eq_id


def fault_tolerance(state: tuple[int, int, int, int, int], transfer_proc, inventory_proc) -> None:
    aud_id, aud2_id, p_id, p2_id, eq_id = state

    # Зупиняємо transfer-service — state-change повинен лишитись з deferred
    _stop(transfer_proc, "transfer-service")
    time.sleep(0.5)
    httpx.post(f"{GATEWAY}/api/equipment/{eq_id}/state-changes",
               json={"to_state": "IN_REPAIR", "reason": "transfer-down test"})
    r = httpx.post(
        f"{GATEWAY}/api/equipment/{eq_id}/state-changes",
        json={"to_state": "WORKING", "reason": "transfer-down test back"},
    )
    _assert(r.status_code == 201, r.text)
    _assert(r.headers.get("X-Journal-Status") == "deferred", r.headers)
    _ok("transfer-service DOWN: state-change у inventory успішний, "
        "X-Journal-Status=deferred (graceful degradation)")

    # /health на gateway → DEGRADED
    h = httpx.get(f"{GATEWAY}/health").json()
    _assert(h["status"] in ("DEGRADED", "DOWN"), h)
    _ok(f"gateway /health → {h['status']} (transfer-service DOWN)")

    # Зупиняємо також inventory-service — transfer вже точно неможливий
    _stop(inventory_proc, "inventory-service")
    time.sleep(0.5)
    r = httpx.post(f"{GATEWAY}/api/transfers", json={
        "equipment_id": eq_id, "from_auditorium_id": aud2_id,
        "to_auditorium_id": aud_id, "from_person_id": p2_id, "to_person_id": p_id,
        "reason": "x"})
    _assert(r.status_code in (503, 502), r.text)
    _ok(f"transfer-service DOWN + inventory DOWN: gateway → {r.status_code} (503)")


def main() -> int:
    here = Path(__file__).resolve().parent
    # Свіжі БД
    for db in (
        here / "user-service" / "users-test.db",
        here / "inventory-service" / "inventory-test.db",
        here / "transfer-service" / "transfer-test.db",
    ):
        if db.exists():
            db.unlink()

    user_proc = _start(here / "user-service", 8101)
    transfer_proc = _start(here / "transfer-service", 8103)
    inventory_proc = _start(here / "inventory-service", 8102)
    gateway_proc = _start(here / "api-gateway", 8100)

    failed = False
    try:
        _wait(USER_URL, name="user-service")
        _wait(INVENTORY_URL, name="inventory-service")
        _wait(TRANSFER_URL, name="transfer-service")
        _wait(GATEWAY, name="api-gateway")
        print("[smoke] усі 4 сервіси UP")
        state = scenario()
        fault_tolerance(state, transfer_proc, inventory_proc)
        print("\n[smoke] ВСІ КЕЙСИ ПРОЙДЕНІ")
    except Exception as e:
        failed = True
        print(f"\n[smoke] FAILED: {e}", file=sys.stderr)
        for proc, name in [
            (user_proc, "user"),
            (inventory_proc, "inventory"),
            (transfer_proc, "transfer"),
            (gateway_proc, "gateway"),
        ]:
            try:
                assert proc.stdout is not None
                print(f"--- {name} log ---", file=sys.stderr)
                print(proc.stdout.read(2048).decode(errors="replace"), file=sys.stderr)
            except Exception:
                pass
    finally:
        for p, n in [(gateway_proc, "gw"), (transfer_proc, "ts"), (inventory_proc, "inv"), (user_proc, "us")]:
            _stop(p, n)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
