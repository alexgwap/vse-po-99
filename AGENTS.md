# Работа с бэкендом «Всё по 99»

## Где что находится

- Приложение на Python 3.14.5 и FastAPI находится в `src/vse_po_99`, тесты в `tests`. Фронтенд развёртывается отдельно. Меняйте зависимости через `uv` и обновляйте `uv.lock` вместе с `pyproject.toml`.
- Доменные правила держите в `domain`, сценарии и интерфейсы в `application`, HTTP и AMQP в `controllers`, реализации PostgreSQL, Redis, S3 и очередей в `infrastructure`. Зависимости собираются через Dishka в `ioc`.
- Для локального запуска используйте `docker-compose.dev.yml`. Caddy доступен на `http://localhost:8080`, origin фронтенда по умолчанию `http://localhost:5173`. S3 воспроизводит Moto, письма перехватываются локально.

## Навигация через graphify

- Для `/graphify` сначала используйте установленный скилл. Если существует `graphify-out/graph.json`, начинайте вопросы по проекту с графа до поиска и чтения исходников. Передавайте это правило субагентам, если они исследуют код. Для задач об ошибках самого графа или по прямому указанию пользователя обращайтесь к исходникам.
- Для точных связей используйте `graphify def`, `callers`, `callees`, `chain`, `importers`, `tests` и `outline`. Для нескольких уровней вызовов добавляйте `--depth 3`. `callers` уже сверяет результат с `rg`. Затем читайте нужные строки файлов.
- Для широкого поиска используйте `graphify query` или `graphify-out/wiki/index.md`, если он есть. Для связей и понятий используйте `graphify path` и `graphify explain`. Раздел Markdown можно открыть через `graphify section`. Полный `GRAPH_REPORT.md` нужен для обзора архитектуры или когда точного запроса недостаточно.
- После изменения кода обновляйте граф командой `graphify update .`. Проверяйте и коммитьте обновлённые артефакты. Большой diff в `graphify-out/graph.json` ожидаем, поскольку граф перезаписывается целиком.

## Проверки и публикация

- Для основных проверок используйте `uv run --locked ruff check`, `uv run --locked ruff format --check` и `uv run --locked pytest`.
- Для PostgreSQL и Redis используйте `sh scripts/integration.sh -m 'redis or postgres'`. Для изолированного кластера pytest нужны бинарники PostgreSQL 18 и Redis в `PATH` или параметры `--pg-bin` и `--redis-server`.
- Для сетевой проверки через Caddy используйте `sh scripts/e2e.sh`. Интеграционные и сквозные скрипты работают с временными Compose-проектами.
- Хуки из `.githooks` проверяют Ruff и Gitleaks и обновляют graphify перед push. В новом клоне их можно включить командой `git config --local core.hooksPath .githooks`.
- Изменения только в Markdown, `docs/`, каталогах скиллов агентов или артефактах `graphify-out/` пропускают Backend CI/CD. Это правило действует для push в `main` и PR в `main`. Если push или PR также меняет исходники, тесты, зависимости, Compose или workflow, CI запускается. Ручной запуск остаётся доступен.

## Продакшен

- Публичный API `https://app-sushi.fastmake.dev` принимает запросы на `/api/v1` и `/api/v1/*` через Cloudflare, Caddy на Ubuntu и FastAPI. `docker-compose.prod.yml` открывает снаружи только TCP 443 для Caddy. PostgreSQL, Redis и RabbitMQ остаются в приватной сети. Worker и scheduler запускаются отдельно. Файлы хранятся в Cloudflare R2, письма отправляет Resend.
- Для API включены Full (strict), Authenticated Origin Pulls и обход кэша. Caddy доверяет `CF-Connecting-IP` только от адресов Cloudflare и передаёт один нормализованный `X-Forwarded-For`. FastAPI принимает этот заголовок от фиксированного IP Caddy, а при прямом запуске использует TCP-адрес. Админ-интерфейс Caddy доступен только на loopback контейнера.
- CORS задаётся точными origin. Для SSE сохраняйте потоковую передачу и `Cache-Control: private, no-store, no-transform`. Для демо используются префиксы `/api/v1/admin` и `/api/v1/staff`.
- GitHub Actions публикует протестированный образ в GHCR и разворачивает его по дайджесту после проверки подписи. Деплой и откат описаны в [инструкции](.github/DEPLOYMENT.md). Секреты и закрытые ключи храните в GitHub Secrets или вне Git.
