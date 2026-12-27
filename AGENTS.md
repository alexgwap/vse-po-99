## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Планируемая архитектура развёртывания

- **Локальная разработка.** `docker-compose.dev.yml` поднимает Caddy на `http://localhost:8080` с конфигурацией `caddy/Caddyfile.dev`. Caddy проксирует запросы в FastAPI. Фронтенд запускается отдельно, его origin по умолчанию `http://localhost:5173`. Для разработки используются эмулятор S3 Moto и перехват писем.
- **Продакшен.** Фронтенд развёртывается отдельно. Запросы к API идут по цепочке Cloudflare → Caddy на Ubuntu 24.04 → FastAPI. Публичный адрес API `https://app-sushi.fastmake.dev`, публичные маршруты `/api/v1` и `/api/v1/*`. `docker-compose.prod.yml` публикует только TCP 443 для Caddy. FastAPI доступен Caddy по выделенной сети Docker. PostgreSQL, Redis и RabbitMQ остаются в приватной сети. Worker и scheduler запускаются отдельными контейнерами, файлы хранятся в Cloudflare R2, письма отправляются через Resend.
- **TLS и IP клиента.** `Full (strict)` и Authenticated Origin Pulls применяются только к `app-sushi.fastmake.dev`. Caddy проверяет клиентский TLS-сертификат и адрес Cloudflare по `caddy/cloudflare.env`. Caddy принимает `CF-Connecting-IP` от доверенных адресов и передаёт один нормализованный `X-Forwarded-For`. FastAPI доверяет только фиксированному адресу Caddy. При прямом запуске источником IP служит TCP-соединение.
- **CORS и потоки.** Разрешаются точные origin фронтенда из настроек приложения. Caddy сохраняет потоковую передачу SSE и выставляет `Cache-Control: private, no-store, no-transform`. Для путей API в Cloudflare предусмотрено отдельное правило `Bypass cache`. Административный интерфейс Caddy доступен только на loopback внутри контейнера.
- **Статус.** Правило `Full (strict)` и AOP для hostname подтверждены через API Cloudflare. Продовый Compose подготовлен в репозитории. Сквозная проверка `Cloudflare → Caddy → FastAPI` остаётся после запуска HTTPS на VPS с серверным сертификатом и открытым CA для AOP. Храните ключи и секреты вне репозитория.
