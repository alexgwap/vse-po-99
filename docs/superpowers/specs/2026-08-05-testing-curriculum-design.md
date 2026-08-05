# Design: Production-уровень тестирование fastapi-email-password (PBL-курс)

- **Дата:** 2026-08-05
- **Формат:** Project-Based Learning. Обучающий, а не «сделать всё за пользователя».
- **Источник идеологии:** [Практическое тестирование приложений на python (Positive Technologies)](https://habr.com/ru/companies/pt/articles/958014/) + чистая архитектура/DDD/dishka DI данного проекта.
- **Статус:** утверждён пользователем. Практика начинается на следующей сессии.

---

## 1. Цель и роли

Научить пользователя писать production-уровень тесты для async-стека (FastAPI + SQLAlchemy async + Redis + Taskiq) на чистой архитектуре с глубоким DI.

**Формат обучения: эталон → практика.**
- На каждом типе тестов ассистент пишет первый образец с подробным разбором «почему именно так».
- Следующий тест того же типа пользователь пишет сам как упражнение (скелет + подсказки); ассистент проверяет и разбирает.

**Ключевой принцип.** При честном DI `monkeypatch` не нужен — если он понадобился, это запах глобального состояния. Зависимости подменяются:
- на **unit**-уровне — через конструкторы интеракторов;
- на **service**-уровне — через оверрайд провайдеров в контейнере dishka.

**Fakes > Mocks по умолчанию.** Mock проверяет взаимодействие («как вызвали»), fake — состояние («что получилось»). Для стораджей/гейтвеев пишем переиспользуемые in-memory фейки, реализующие те же протоколы. Моки-шпионы применяем точечно — например, проверить, что `TaskManager.send_confirmation` вызван ровно один раз с нужным токеном, или что `TransactionManager.commit()` вызван раньше отправки письма.

---

## 2. Тестовая пирамида (строгая)

Каждая единица логики проверяется **на одном** уровне. Дублирование бизнес-веток между уровнями запрещено.

| Уровень | Что проверяем | Инфраструктура | Пример |
|---|---|---|---|
| **Unit** (много, ~мс) | Вся ветвистая бизнес-логика интеракторов | Фейки/шпионы протоколов; реальные БД/Redis не трогаются | Регистрация с занятым email → `UserAlreadyExistsError`, коммита нет, письмо не ушло |
| **Integration** (мало, точечно) | Контракт адаптера с внешней системой: SQL, сериализация, TTL | Реальные Postgres + Redis (alpine, testcontainers) | `UserDBGateway.create` дважды с одним email → второй раз `None`; `RedisOneTimeTokenStore.consume` реально одноразовый |
| **Service** (тонкий слой) | Проводка HTTP → интерактор → ответ/коды; сериализация схем; DI-склейка | FastAPI TestClient (`httpx.ASGITransport`) + dishka-override; инфра-зависимости — фейки | `POST /register` → 201; повтор → 409; happy-path verify |

**Определение service-теста (зафиксировано осознанно):** тест через внешний интерфейс приложения (HTTP или AMQP) с подменой инфраструктурных зависимостей. Термин из таксономии Фаулера; каталог называется `service/` несмотря на отсутствие слоя «service» в архитектуре — определение закрепляется в `tests/service/README` и здесь.

**Правило против дублирования:** валидацию бизнес-веток НЕ повторяем в service-тестах. На service-уровне — 1 happy-path + ключевые статус-коды ошибок; остальное живёт в unit.

---

## 3. Инструментарий (добавить в dev-группу)

| Инструмент | Назначение | Уровень |
|---|---|---|
| `pytest-asyncio` (есть, режим `auto`) | Async-тесты; разберём event loop scope (`loop_scope="session"` для дорогих фикстур) | все |
| `polyfactory` | Типобезопасные фабрики данных от dataclass/Pydantic; знает доменные типы и схемы | все |
| `testcontainers[postgres,redis]` | Эфемерные контейнеры `postgres:18-alpine`, `redis:8-alpine` (совпадают с compose) | integration |
| `dirty-equals` | Выразительные ассерты (`IsUUID`, `IsNow`, `IsPartialDict`) | все |
| `httpx.ASGITransport` | Прогон FastAPI в памяти, без реального порта | service |
| `time-machine` | Контроль времени для TTL-логики токенов/сессий без реального `sleep` | integration/unit |

**Почему polyfactory, а не голый Faker:** фабрики строятся от типов (`User`, DTO, request-схемы), дают валидные объекты по умолчанию и типобезопасность.

---

## 4. Структура каталога тестов

```
tests/
  conftest.py                # корневые фикстуры: settings-override, event loop policy
  fakes/                     # переиспользуемые in-memory реализации протоколов
    user_gateway.py          # FakeUserGateway (dict-хранилище)
    token_store.py           # FakeOneTimeTokenStore
    task_manager.py          # SpyTaskManager (записывает вызовы)
  factories/                 # polyfactory-фабрики
    user.py                  # UserFactory, RegisterRequestFactory
  unit/
    interactors/
      test_register.py
      test_verify_email.py
  integration/
    conftest.py              # testcontainers: pg_container, redis_container (session scope)
    db/test_user_gateway.py
    redis/test_one_time_token_store.py
  service/
    conftest.py              # app factory + dishka overrides, http_client
    README                   # определение service-теста
    test_auth_register.py
```

---

## 5. Разбор первого среза: **Register + Verify email**

### Unit — `RegisterInteractor` (`application/interactors/auth.py:41`)
Подменяем фейками/шпионами: `PasswordValidator`, `PasswordHasher`, `UserSaver`, `EmailVerificationTokenStore`, `TaskManager`, `UUIDGenerator`, `TransactionManager`.

Сценарии:
1. **Happy-path:** юзер создан; `trx.commit()` вызван **до** отправки письма; токен передан в `send_confirmation`.
2. **Email занят** (`user_saver.create` → `None`): `UserAlreadyExistsError`; `commit` **не** вызван; письмо **не** ушло.
3. **Невалидный пароль:** исключение валидатора; до `user_saver` не дошли.

Инвариант «commit раньше письма» ловится именно шпионом-`TaskManager` + шпионом-`TransactionManager` (проверка порядка вызовов).

### Unit — `VerifyEmailInteractor` (`auth.py:92`)
1. Битый токен → `InvalidVerificationTokenError`.
2. Токен валиден, но юзер исчез → `UserNotFoundError`.
3. Happy-path → `update(is_verified=True)` + `commit`.

### Integration — `UserDBGateway` (`infrastructure/db/gateways/user.py:13`)
Реальный Postgres. Проверяем Postgres-контракт, который **нельзя** воспроизвести на sqlite:
- `create` с занятым email → `None` (строка 27);
- `read_by_email` — уникальность/регистр;
- `update` игнорирует `None`-поля (строка 60).

Здесь же — транзакционная изоляция тестов (каждый тест в откатываемой транзакции).

### Integration — `RedisOneTimeTokenStore` (`infrastructure/token/one_time.py:7`)
Реальный Redis:
- `peek` не удаляет; `consume` удаляет (одноразовость через `getdel`);
- namespace-изоляция ключей;
- TTL реально ставится (проверка через `time-machine` или `pttl`).

### Service — `POST /register` + verify
Реальная сборка dishka с оверрайдами: `TaskManager` → spy (нет реального RabbitMQ), `EmailGateway` → fake. Postgres/Redis — реальные контейнеры из integration-слоя (переиспользуем).

Сценарии:
1. `POST /register` → 201 + тело ответа.
2. Повтор того же email → 409.
3. Достаём токен из spy-`TaskManager` → завершаем verify → пользователь `is_verified`.

---

## 6. Необходимый рефактор тестируемости

`main.py:30-40` собирает `app` и контейнер как модульные глобалы на import — подменять провайдеры для service-тестов нельзя. Выносим фабрики (прод-энтрипоинт сохраняется):

```python
def build_container(*overrides: Provider) -> AsyncContainer: ...
def create_app(container: AsyncContainer | None = None) -> FastAPI: ...

app = create_app()   # прод-поведение не меняется
```

Оверрайд провайдеров в dishka — через `provide(..., override=True)` в тест-провайдере, добавленном последним. Точный актуальный API dishka сверяется по документации перед практикой.

---

## 7. Скорость и отсутствие дублирования

- **Argon2 в тестах:** снизить стоимость через тестовый `PasswordConfig` (минимальные параметры) или фейк-хешер на unit/service; реальный Argon2 гоняем в 1–2 integration-тестах. Иначе каждый тест с регистрацией тормозит на сотни мс.
- **Контейнеры — `scope="session"`:** поднимаются один раз на прогон.
- **Между тестами — откат транзакции / `FLUSHDB`**, не пересоздание схемы.
- **Миграции:** тестовая БД получает `alembic upgrade head` один раз per session (не `create_all`) — тестируем реальную схему.
- **Маркеры** `@pytest.mark.unit|integration|service` → `pytest -m unit` для мгновенного цикла; полный прогон в CI.

---

## 8. Дорожная карта модулей

1. **Register + Verify** — первый срез, эталон всех трёх уровней + инфраструктура. ← начинаем.
2. **Login → 2FA → Session** — самый сложный поток; реальный Redis + `time-machine`.
3. **Products CRUD** — кэширующий гейтвей (`CachedUserGateway`/`CachedProductGateway`), инвалидация кэша, пагинация.
4. **Photo upload** — presigned-URL флоу, фейк S3-storage, конвертация в WebP.
5. **Taskiq worker** — тестирование тасков через `InMemoryBroker`, `SmartRetryMiddleware`.
6. **CI** — GitHub Actions (service-контейнеры / testcontainers).

---

## 9. Первый шаг практики (следующая сессия)

1. Поставить tooling (раздел 3).
2. Написать `tests/conftest.py` + фейки (`fakes/`).
3. Эталонный unit-тест `test_register.py` с полным разбором.
4. Пользователь пишет `test_verify_email.py` как упражнение; ассистент проверяет и разбирает.

---

## Технические ловушки (зафиксировано)

- **sqlite in-memory для Postgres-гейтвея — ловушка.** Не воспроизводит `ON CONFLICT`, поведение uuid, регистр email и пр. → зелёные врушки или красные не по делу. Контракт гейтвея тестируем только на реальном Postgres.
- **Модульный глобал `app`** — блокирует подмену провайдеров; решается фабрикой (раздел 6).
- **Стоимость Argon2** — доминирует во времени тестов; изолируется (раздел 7).
- **Event loop scope** в `pytest-asyncio` — дорогие session-фикстуры (контейнеры) требуют согласованного `loop_scope`.
