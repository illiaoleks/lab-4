# Звіт. Лабораторна робота №4

## Тема
Мікросервіси. Декомпозиція моноліту.

## Мета роботи
Декомпозувати моноліт «Облік техніки для комплексних робіт» з ЛР №3
на щонайменше три незалежні мікросервіси з власними БД, налаштувати
міжсервісну REST-взаємодію, додати API Gateway та продемонструвати
поведінку системи при недоступності частини сервісів.

## Короткі теоретичні відомості

### Принципи мікросервісної архітектури
- Single Responsibility / Bounded Context — кожен сервіс відповідає
  за окрему доменну область.
- Database per service — кожен сервіс володіє своїми даними; інші
  отримують їх лише через API.
- Слабка зв’язаність через стабільні контракти (REST/HTTP, gRPC,
  події).
- Незалежне розгортання та масштабування.

### Межі відповідальності у нашому домені
| Контекст         | Сутності                | Сервіс              |
|------------------|-------------------------|---------------------|
| Identity (хто)   | ResponsiblePerson       | user-service        |
| Inventory (що)   | Equipment, Auditorium   | inventory-service   |
| Operations (як)  | TransferAct, OperationEvent | transfer-service |

### Міжсервісна взаємодія
Синхронна REST-взаємодія через тонкі HTTP-клієнти:
- `UserClient` (inventory→user, transfer→user) — отримання Person;
- `InventoryClient` (transfer→inventory) — отримання Equipment,
  PATCH location;
- `TransferClient` (inventory→transfer) — журналювання state-change.

### API Gateway
`api-gateway` (порт 8100) — єдина точка входу. Маршрутизує запити
за URL-prefix, проксіює тіло та заголовки (включаючи X-Request-Id
для трасування), агрегує /health.

## Постановка задачі

### Опис вихідної монолітної системи
Один FastAPI-процес з SQLAlchemy/SQLite, 4 ORM-моделі в одній БД,
сервіси перетинають межі агрегатів усередині одного процесу (Лаб №3).

### Логіка декомпозиції
1. Виділили три обмежені контексти за доменними областями.
2. Розрізали ORM-моделі: Equipment + Auditorium → inventory;
   Person → user; TransferAct + Operation → transfer.
3. Замінили доменні `from .models_db import …` на REST-виклики
   через тонкі клієнти, де агрегат живе в іншому сервісі.
4. Додали API Gateway з маршрутизацією + агрегованим health.
5. Зробили внутрішній endpoint `POST /api/internal/operations/state-change`
   у transfer-service — для повідомлення про зміни стану з
   inventory-service (не експонується через Gateway).

### Перелік сервісів
- user-service       (8101)  →  /api/persons
- inventory-service  (8102)  →  /api/auditoriums, /api/equipment
- transfer-service   (8103)  →  /api/transfers, /api/operations
- api-gateway        (8100)  →  фасад

## Проєктування

### Схема мікросервісної архітектури

```
                      ┌──────────────┐
                      │   Client     │
                      └──────┬───────┘
                             │  http :8100
                      ┌──────▼───────┐
                      │ api-gateway  │
                      └──┬──┬──────┬─┘
                  /persons │/equipment, /auditoriums
                          /│        │  /transfers, /operations
                          ▼         ▼               ▼
                 user-service  inventory-service  transfer-service
                    :8101           :8102               :8103
                      │                │                 │ │
                      │                │  GET person     │ │
                      │  ◀──────────── │ ◀───────────────┘ │
                      │                │  GET equip       ◀┘
                      │                │  PATCH location
                      │                │ ─────────────────▶
                      │                │
                      │                │  POST internal/state-change (best-effort)
                      │                └──────────────────▶
                      │                                   transfer-service
                      ▼                ▼                  ▼
                 users.db          inventory.db       transfer.db
```

### Взаємодія між сервісами

| Coller            | Callee              | Endpoint                                | Поведінка при помилці |
|-------------------|---------------------|-----------------------------------------|-----------------------|
| inventory-service | user-service        | GET /api/persons/{id}                   | 503 (UpstreamUnavailable) |
| inventory-service | transfer-service    | POST /api/internal/operations/state-change | best-effort: deferred |
| transfer-service  | inventory-service   | GET /api/equipment/{id}                 | 503 (UpstreamUnavailable) |
| transfer-service  | inventory-service   | PATCH /api/equipment/{id}/location      | прокидає 400/404/503 |
| transfer-service  | user-service        | GET /api/persons/{id}                   | 503 / 404 |
| api-gateway       | будь-який           | proxy                                   | 503 при timeout/refused |

### Порти, БД, конфігурація
ENV `APP_PROFILE` ∈ {dev,test,prod} визначає БД-файл та URL upstream-ів.
У `prod` усі URL обов’язкові.

## Реалізація

### user-service
Один агрегат (Person). CRUD + delete. Власна БД `users-*.db`.

### inventory-service
Equipment + Auditorium. Власна БД. EquipmentService:
- викликає UserClient для верифікації person при create/update/transition/apply_location;
- викликає TransferClient (best-effort) на /api/internal/operations/state-change.

### transfer-service
TransferAct + OperationEvent. TransferService.execute:
1. idempotency check;
2. cross-service pre-validation;
3. локальний COMMIT DRAFT-акту;
4. PATCH location у inventory;
5. локальний COMMIT COMPLETED + журнал;
6. при помилці → COMMIT FAILED + журнал.

Internal endpoint `/api/internal/operations/state-change` доступний
лише для inventory-service.

### api-gateway
Без БД. Маршрутизує по `path.startswith(...)`. Проксіює GET/POST/PUT/
PATCH/DELETE з усіма заголовками (включно X-Request-Id) та body.
Власний агрегований /health (асинхронні паралельні запити до
upstream через `asyncio.gather`).

### Cross-cutting concerns
- **Request-ID** проброшено крізь Gateway → service → клієнт → service
  (через заголовок X-Request-Id).
- **Глобальний exception-handler** в кожному сервісі повертає JSON у
  форматі `{timestamp, status, code, message, path, request_id}`.
- **Конфігураційні профілі** `dev/test/prod` (ENV-overrides).
- **Health-check** триярусна: live / ready / повний (з upstream).

## Тестування

`smoke_test.py` запускає всі 4 процеси, виконує сценарії крізь
Gateway:

```
[smoke] усі 4 сервіси UP
  [PASS] gateway → inventory: POST auditoriums x2 → 1,2
  [PASS] gateway → user: POST persons x2 → 1,2
  [PASS] gateway → inventory: POST equipment → 1 (inventory→user)
  [PASS] cross-service: equipment з неіснуючою person → 404
  [PASS] state-change → BROKEN, X-Journal-Status=recorded
  [PASS] transfer-service зафіксував STATE_CHANGE через internal endpoint
  [PASS] transfer COMPLETED через gateway (transfer→inventory+user)
  [PASS] idempotency: повторний POST → той самий transfer.id
  [PASS] equipment.current_auditorium_id оновлено крізь inventory
  [PASS] gateway /health агрегує UP трьох сервісів
  [PASS] transfer-service DOWN: state-change у inventory deferred
  [PASS] gateway /health → DEGRADED (transfer-service DOWN)
  [PASS] transfer + inventory DOWN: gateway → 503

[smoke] ВСІ КЕЙСИ ПРОЙДЕНІ
```

### Імітація недоступності одного з сервісів
- transfer-service зупинено → state-change у inventory успішно
  виконується, але журнал не пишеться (X-Journal-Status=deferred);
- inventory-service зупинено → transfer повертає 503 (UpstreamUnavailable);
- API Gateway /health стає DEGRADED.

## Аналіз

### Порівняння моноліту з мікросервісами

| Аспект              | Моноліт (ЛР №3)        | Мікросервіси (ЛР №4)                    |
|---------------------|------------------------|------------------------------------------|
| Процеси             | 1                      | 4 (3 сервіси + gateway)                  |
| БД                  | 1                      | 3 (по одній на сервіс)                   |
| FK цілісність       | через PostgreSQL/SQLite| soft FK + REST-валідація                 |
| Транзакції          | локальні ACID          | локальні ACID + compensating actions     |
| Connectivity        | in-process             | HTTP, network                            |
| Незалежний деплой   | ні                     | так                                      |
| Масштабування       | вертикальне            | горизонтальне (по контекстах)            |
| Single point of failure | весь процес       | окрема залежність → graceful degradation |
| Складність експлуатації | низька             | вища (DNS, health, тоймаути, моніторинг) |

### Переваги
- Чітке розділення відповідальності.
- Можливість незалежно еволюціонувати кожен сервіс.
- Часткова доступність системи навіть при downtime деяких сервісів.

### Недоліки
- Подвоєння інфраструктурного коду (db, logging, exceptions у кожному).
- Мережевий шар: latency, timeouts, ретраї, ідемпотентність.
- Розподілена консистентність: відсутні розподілені ACID-транзакції;
  необхідні compensating actions / saga / outbox patterns.
- Operational overhead: трасування, кореляція логів, моніторинг.

### Ускладнення розгортання
Локально потрібно запускати 4 процеси одночасно з налаштованими
upstream URL. Це частково вирішується у Lab 5 (docker-compose) та
Lab 6 (Kubernetes Services + DNS).

## Висновки

Моноліт з ЛР №3 декомпозовано на три бізнес-сервіси (Inventory,
User, Transfer) + API Gateway. Реалізовано повноцінні cross-service
контракти, формалізовано режими помилок (404, 400, 503), додано
ідемпотентність актів передачі, агрегований health-check у Gateway
та повну демонстрацію відмовостійкості. Архітектура готова до
контейнеризації (ЛР №5) та оркестрації в Kubernetes (ЛР №6) без
змін бізнес-коду — лише через перевизначення `*_SERVICE_URL`.
