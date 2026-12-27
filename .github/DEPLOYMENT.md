# CI/CD backend

Pull requests и push в `main` с изменениями кода или конфигурации запускают Ruff, Gitleaks, pytest, интеграционные тесты PostgreSQL и Redis и сетевые тесты через Caddy. GitHub хранит JUnit и coverage семь дней. Кэш Python зависит от `uv.lock`, кэш BuildKit хранит слои AMD64. На `main` образ из E2E публикуется в GHCR и подписывается через GitHub Artifact Attestations.

Push и PR только с Markdown, файлами из `docs/`, скиллами агентов или артефактами graphify пропускаются. Ручной запуск доступен через `workflow_dispatch`.

После публикации GitHub проверяет подпись и при `DEPLOY_ENABLED=true` разворачивает образ по дайджесту в environment `production`. Telegram получает результаты проверок, публикации и деплоя на `main`, включая ошибки.

## GitHub

| Где | Имена |
| --- | --- |
| Repository variables | `DEPLOY_ENABLED` |
| Repository secrets | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` |
| Environment `production` variables | `API_HOST`, `FRONTEND_ORIGIN`, `VPS_HOST`, `VPS_PORT`, `VPS_USER`, `VPS_KNOWN_HOSTS`, `RESEND_SENDER`, `R2_ENDPOINT`, `R2_BUCKET`, `R2_PUBLIC_ORIGIN` |
| Environment `production` secrets | `VPS_SSH_KEY`, `PROD_ENV` |

`VPS_KNOWN_HOSTS` содержит заранее проверенный публичный SSH host key. `VPS_SSH_KEY` содержит выделенный закрытый ключ деплоя. `PROD_ENV` содержит девять строк Compose dotenv из шаблона [.env.prod.example](../.env.prod.example), у которых ключи относятся к паролям PostgreSQL, Redis, RabbitMQ, pepper, подписи сессий, токену Resend и реквизитам R2. Установите эти значения один раз. Для ротации паролей существующего PostgreSQL и RabbitMQ согласованно меняйте серверные учётные записи и GitHub Secret.

```sh
gh secret set PROD_ENV --repo alexgwap/vse-po-99 --env production < /path/to/compose-secrets.env
gh secret set TELEGRAM_BOT_TOKEN --repo alexgwap/vse-po-99
gh secret set TELEGRAM_CHAT_ID --repo alexgwap/vse-po-99
```

## VPS

Пользователь деплоя должен иметь доступ к Docker. Корневой каталог сертификатов Caddy находится в `/etc/vse-po-99/caddy-tls`. Разместите в нём серверный сертификат Cloudflare Origin CA `origin.pem`, его закрытый ключ `origin.key` и публичный CA для per-hostname AOP `aop-ca.pem`. Контейнер читает их как UID/GID `10001:10001`. Порт TCP 443 должен быть доступен Cloudflare.

При успешном запуске Compose workflow проверяет публичный `/api/v1/home` и заголовки Cloudflare, затем обновляет указатели `~/vse-po-99/current` и `~/vse-po-99/previous`. Перед очередным обновлением PostgreSQL сохраняется в закрытом каталоге `~/vse-po-99`.

После успешного деплоя скрипт закрепляет два последних образа тегами `vse-po-99:retained-current` и `vse-po-99:retained-previous`. Он удаляет устаревшие ссылки на дайджесты образов проекта, если на них нет контейнеров, затем выполняет `docker image prune` с фильтром проекта. Резервные копии PostgreSQL и Docker-тома сохраняются. Хранение резервных копий и каталогов релизов управляется отдельно.

Откат приложения допустим, когда предыдущий образ совместим с текущей схемой. После неудачного деплоя используйте `current` для возврата к последнему проверенному релизу. После успешного деплоя используйте `previous`:

```sh
release=$(readlink "$HOME/vse-po-99/previous")
docker compose -p vse-po-99 --env-file "$release/.env.prod" \
  -f "$release/docker-compose.prod.yml" up -d --no-build --wait
curl -fsS https://app-sushi.fastmake.dev/api/v1/home
```

Для несовместимой миграции восстановите состояние отдельно из проверенной резервной копии. Старый контейнер может потребоваться восстановить из GHCR по дайджесту.

## Локальные Git-хуки

Установите `uv`, `graphify` и `gitleaks`, затем выполните:

```sh
git config --local core.hooksPath .githooks
```

Перед коммитом Ruff исправляет и форматирует Python-файлы. Если Ruff внёс изменения, проверьте их и добавьте в индекс. При push хук обновляет graphify и требует включить обновлённый граф в коммит. Хуки проверяют секреты в индексе и истории соответственно.
