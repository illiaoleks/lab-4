# Лабораторна робота №4 — Мікросервісна декомпозиція

Моноліт з ЛР №3 декомпозовано на **3 мікросервіси + API Gateway**.

## Сервіси

| Сервіс             | Порт | БД                  | Відповідальність                                         |
|--------------------|------|---------------------|----------------------------------------------------------|
| **api-gateway**    | 8100 | —                   | Єдиний вхід; маршрутизація + агрегований `/health`       |
| **user-service**   | 8101 | `users-*.db`        | Persons CRUD                                             |
| **inventory-service** | 8102 | `inventory-*.db` | Equipment + Auditorium + state-machine                   |
| **transfer-service** | 8103 | `transfer-*.db`  | TransferAct + OperationEvent (журнал)                    |

## Cross-service flow

```
Client
  │
  ▼
api-gateway (8100)
  ├── /api/persons*       ──▶ user-service (8101)
  ├── /api/auditoriums*   ──▶ inventory-service (8102)
  ├── /api/equipment*     ──▶ inventory-service (8102)
  └── /api/transfers*     ──▶ transfer-service (8103)
      /api/operations*    ──▶ transfer-service (8103)
                           │
                           ├── GET equipment           ──▶ inventory-service
                           ├── PATCH equipment/location──▶ inventory-service
                           ├── GET persons             ──▶ user-service
                           └── журналує operations локально

inventory-service (state-change):
   ├── оновлює status у власній БД
   └── POST /api/internal/operations/state-change ──▶ transfer-service
       (best-effort: при DOWN відповідь має X-Journal-Status=deferred)
```

## Запуск

```bash
cd Lab4
pip3 install -r user-service/requirements.txt
pip3 install -r api-gateway/requirements.txt

# 4 окремих термінали:
./user-service/run.sh
./inventory-service/run.sh
./transfer-service/run.sh
./api-gateway/run.sh

# Тест (запускає все автоматично через subprocess):
python3 smoke_test.py
```

## Продемонстровані вимоги «високого рівня»

- ✅ **Складна доменна модель** — 4 сутності + журнал у 3 bounded contexts.
- ✅ **Cross-service contracts** через REST (UserClient, InventoryClient,
  TransferClient).
- ✅ **API Gateway** з маршрутизацією + федеративним health.
- ✅ **Конфігураційні профілі** (`APP_PROFILE=dev|test|prod`) у всіх сервісах.
- ✅ **Health-check** ієрархія: `/health/live`, `/health/ready`,
  `/health` (з upstream-залежностями).
- ✅ **Демонстрація відмовостійкості**:
  - state-change у inventory працює навіть при downtransfer-service
    (X-Journal-Status: deferred);
  - transfer повертає 503 коли inventory-service down;
  - gateway /health → DEGRADED коли упало хоч одне ланцюгове ланка.
- ✅ **Транзакційна логіка** локальна у кожному сервісі, +
  компенсаційні дії при FAILED-transfer.
- ✅ **Idempotency** на TransferAct через `idempotency_key`.

## Smoke-тест результат

```
[smoke] усі 4 сервіси UP
  [PASS] gateway → inventory-service: POST auditoriums x2 → 1,2
  [PASS] gateway → user-service: POST persons x2 → 1,2
  [PASS] gateway → inventory-service: POST equipment → 1 (inventory→user)
  [PASS] cross-service: equipment з неіснуючою person → 404
  [PASS] state-change → BROKEN, X-Journal-Status=recorded
  [PASS] transfer-service зафіксував STATE_CHANGE через internal
  [PASS] transfer COMPLETED через gateway (orchestration)
  [PASS] idempotency: повторний POST → той самий transfer.id
  [PASS] equipment.current_auditorium_id оновлено крізь inventory
  [PASS] gateway /health агрегує UP трьох сервісів
  [PASS] transfer-service DOWN: state-change deferred (graceful)
  [PASS] gateway /health → DEGRADED (transfer-service DOWN)
  [PASS] transfer + inventory DOWN: gateway → 503

[smoke] ВСІ КЕЙСИ ПРОЙДЕНІ
```
