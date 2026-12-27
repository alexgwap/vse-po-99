# Всё по 99

Бэкенд доставки для ресторана в Тюмени. Использует FastAPI, PostgreSQL, Redis и RabbitMQ. Фронтенд развёртывается отдельно.

## Локальный запуск

```sh
docker compose -f docker-compose.dev.yml up -d --build --wait
curl -fsS http://localhost:8080/api/v1/home
```

[Swagger UI](http://localhost:8080/docs) доступен через Caddy. Настройки разработки описаны в [.env.example](.env.example).

- [Работа с репозиторием и проверки](AGENTS.md)
- [CI/CD и деплой](.github/DEPLOYMENT.md)
