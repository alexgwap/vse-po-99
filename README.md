# Всё по 99 · Backend

Сервер одной точки доставки в Тюмени. Python 3.14.5, FastAPI, Dishka, PostgreSQL 18, Redis 8, RabbitMQ 4, FastStream, TaskIQ, S3 и Caddy. Код лежит в `src/vse_po_99`. Фронтенд собирается отдельно.

- [Контракты REST и SSE](docs/api.md)
- [Аудит, архитектура и метрики для защиты](docs/architecture.md)
- [Планы PostgreSQL и сверка итогов](docs/postgres.sql)
- [Запуск на VPS](#запуск-на-vps)
- [GitHub Actions и деплой](.github/DEPLOYMENT.md)

## Локальный запуск

Нужен Docker Compose v2.30 или новее. Для настройки dev используйте переменные `DEV_*` из [.env.example](.env.example). По умолчанию Caddy слушает `http://localhost:8080`, фронтенд открывается на `http://localhost:5173`, Moto слушает `http://localhost:9000`.

```sh
docker compose -f docker-compose.dev.yml up -d --build --wait
curl -fsS http://localhost:8080/api/v1/home
```

[Swagger UI](http://localhost:8080/docs) доступен через Caddy. Moto хранит объекты в памяти. После перезапуска Moto выполните `docker compose -f docker-compose.dev.yml run --rm bucket` и загрузите фотографии повторно. Почта остаётся в локальном Redis.

## Запуск на VPS

1. Установите Docker Engine 25+ и Docker Compose v2.33.1 или новее. Скопируйте [.env.prod.example](.env.prod.example) в `.env.prod`, задайте права `600` и заполните обязательные поля. Для каждого локального секрета сгенерируйте отдельное значение командой `openssl rand -hex 32`. Укажите точный origin фронтенда, реквизиты R2 и проверенного отправителя Resend.
2. Укажите API hostname в `API_HOST`, если он отличается от `app-sushi.fastmake.dev`. В `CADDY_TLS_DIR` положите `origin.pem`, `origin.key` и `aop-ca.pem`. Контейнер Caddy читает их как UID/GID `10001:10001`. Закрытый ключ должен быть доступен только владельцу.
3. Для API hostname в Cloudflare включите проксирование, Full (strict), Authenticated Origin Pulls и обход кэша для `/api/v1` и `/api/v1/*`. Для заранее собранного образа укажите его дайджест в `APP_IMAGE` и задайте `APP_PULL_POLICY=missing`.

```sh
docker compose --env-file .env.prod -f docker-compose.prod.yml config --quiet
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build --wait
curl -fsS https://app-sushi.fastmake.dev/api/v1/home
```

Для готового образа используйте `up -d --no-build --wait`. В prod запускаются один процесс Uvicorn и один воркер Taskiq. Taskiq использует штатную параллельность внутри одного воркера. При остановке задано до 25 секунд на ожидание задач и до 10 секунд на закрытие брокера. Сохраняйте по одной реплике API и worker, пока на это рассчитана логика идемпотентности. Первый запуск инициализирует PostgreSQL, применяет миграции и выдаёт права роли приложения. Для постоянных сервисов задано 3296 МиБ суммарного лимита; остаётся около 800 МиБ на хосте с 4 ГиБ. Лимиты CPU задают потолок каждого сервиса при общей конкуренции за два ядра. Redis сохраняет состояние в AOF и использует `noeviction`, чтобы при заполнении памяти не удалять действующие сессии. При изменении размера пула учитывайте 8 подключений на процесс по умолчанию и лимит 40 на сервере. PostgreSQL, Redis и RabbitMQ хранят данные в именованных томах. Переменные первоначальной инициализации PostgreSQL и RabbitMQ применяются при создании пустых томов. Для действующих данных меняйте пароли через сами сервисы.

## Первый администратор

1. Создайте тестовый аккаунт через POST /api/v1/auth/register. Для демонстрации подойдёт адрес owner@example.org. Дождитесь задания worker. Dev-почта перехватывается локально, в Redis доступно последнее письмо в течение 300 секунд. Читайте его только в личном терминале. Подставляйте свой адрес.
2. Выполните первую команду ниже. Передайте последний сегмент ссылки в поле token запроса POST /api/v1/auth/verify-email.
3. Вторая команда один раз назначает уже подтверждённого пользователя администратором и создаёт запись аудита. Запускайте её **до первого входа**. Если запись не возвращена, проверьте адрес, подтверждение и наличие администратора. Последующие назначения делайте через API.
4. Вызовите POST /api/v1/auth/login. Получите код той же командой чтения письма. Передайте login_token и code в POST /api/v1/auth/2fa/verify. Проверьте GET /api/v1/me/contact. В dev не используйте персональные данные.

```sh
docker compose -f docker-compose.dev.yml exec redis redis-cli GET demo:mail:owner@example.org
docker compose -f docker-compose.dev.yml exec -T postgres sh -c 'exec psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v email=owner@example.org' < scripts/first_admin.sql
```

## Демокаталог

Список и соответствие имён файлов лежат в [demo.json](src/vse_po_99/demo.json). Скопируйте в локальную папку demo-images разрешённые фотографии с именами crunch.jpg, tempura.jpg, banzai.jpg, udon.jpg, sauce.jpg, wasabi.jpg, ginger.jpg, sticks.jpg и set.jpg. UUID возвращает команда назначения администратора.

```sh
docker compose -f docker-compose.dev.yml run --rm --no-deps -v "$PWD/demo-images:/images:ro" backend python -m vse_po_99.demo "$ADMIN_UUID" /images
```

Без соответствующего файла создаётся черновик. Повторный запуск оставляет опубликованные и архивные позиции без изменений. Цены, состав, принадлежность к категориям и условия показа демонстрационные. Названия «Кранч» и «Банзай» сверены с [витриной ресторана](https://xn--99-dlcm9bfm.xn--p1ai/). Уточните у Елены рецепты, вес, ккал на 100 г, фотографии, актуальные цены и текст политики перед публикацией. Цена берётся из products.price. Демозагрузчик ограничен локальными хостами и БД fastapi_app или vse_po_99_test.

## Проверки

Быстрые доменные тесты запускаются без сервисов. Для Redis-проверок нужен
`redis-server` в PATH или путь к нему через `--redis-server=/путь/к/redis-server`.
Фикстура запускает отдельный Redis без TCP и persistence и завершает его после прогона.

```sh
uv run pytest -m unit
uv run pytest -m redis
```

Интеграции PostgreSQL создают отдельный кластер и отдельную базу на тест.
Нужны бинарники PostgreSQL 18 с `pg_trgm`. Можно передать каталог с
`pg_ctl`, `initdb` и `psql` через `--pg-bin`.

```sh
uv run pytest -m postgres --pg-bin=/путь/к/postgresql/bin
```

Сквозной прогон поднимает временный стек с Caddy, двумя API, worker,
scheduler, RabbitMQ, PostgreSQL, Redis и Moto. Письма остаются в локальном
Redis. После прогона скрипт удаляет только временный Compose-проект.

```sh
sh scripts/e2e.sh
sh scripts/e2e.sh --load -s
```

```sh
uv sync --locked --python 3.14.5
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy src
sh scripts/integration.sh
```

Скрипт поднимает отдельный Compose со случайными портами. Он проверяет переход до head, откат до base, повторное обновление, alembic check и pytest. В конце он удаляет только временный проект. Обычный pytest без отдельных сервисов пропускает интеграционные проверки. Для планов запросов на демобазе используйте psql с теми же параметрами подключения и перенаправлением из docs/postgres.sql.

Остановить локальный стек без удаления томов можно командой `docker compose -f docker-compose.dev.yml down`.
