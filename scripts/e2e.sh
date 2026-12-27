#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
project="vse99e2e$(date +%s)$$"
compose() {
    docker compose --env-file /dev/null -p "$project" -f docker-compose.test.yml -f docker-compose.e2e.yml "$@"
}
trap 'compose down --volumes' EXIT
export E2E_APP_IMAGE="${E2E_APP_IMAGE:-vse-po-99-e2e:local}"
export TEST_REDIS_PASSWORD="${TEST_REDIS_PASSWORD:-local_test_only}"
if [ "${E2E_SKIP_BUILD:-0}" = "1" ]; then
    docker image inspect "$E2E_APP_IMAGE" >/dev/null
else
    docker build -t "$E2E_APP_IMAGE" .
fi
compose up -d --wait --wait-timeout 120
export VSE99_E2E_PROJECT="$project"
VSE99_E2E_CADDY=$(compose port caddy 80)
VSE99_E2E_SECOND=$(compose port backend-second 8000)
VSE99_E2E_REDIS=$(compose port redis 6379)
VSE99_E2E_S3=$(compose port moto 5000)
export VSE99_E2E_CADDY VSE99_E2E_SECOND VSE99_E2E_REDIS VSE99_E2E_S3
suite=tests/e2e
marker=e2e
if [ "${1:-}" = "--load" ]; then
    shift
    suite=tests/performance
    marker=performance
fi
if ! .venv/bin/python -m pytest -m "$marker" "$suite" "$@"; then
    compose ps -a
    compose logs --tail=35 backend backend-second worker scheduler caddy
    exit 1
fi
