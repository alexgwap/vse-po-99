#!/bin/sh
# Disposable project, random loopback ports. Never reference the dev or VPS volumes.
set -eu
cd "$(dirname "$0")/.."
project="vsepo99test$(date +%s)$$"
vse_po_99_test_compose() {
    docker compose --env-file /dev/null -p "$project" -f docker-compose.test.yml "$@"
}
trap 'vse_po_99_test_compose down --volumes' EXIT
vse_po_99_test_compose up --wait --wait-timeout 120
export VSE_PO_99__POSTGRES__HOST=127.0.0.1 VSE_PO_99__POSTGRES__USER=postgres
export VSE_PO_99__POSTGRES__DB=vse_po_99_test VSE_PO_99__POSTGRES__PASSWORD=local_test_only
export VSE_PO_99__REDIS__HOST=127.0.0.1 VSE_PO_99__REDIS__DEFAULT_DB=1
export VSE_PO_99__REDIS__PASSWORD="${TEST_REDIS_PASSWORD:-local_test_only}"
export VSE_PO_99__RABBIT__HOST=127.0.0.1 VSE_PO_99__RABBIT__USER=guest VSE_PO_99__RABBIT__PASSWORD=guest
export VSE_PO_99__RABBIT__VHOST=/ VSE_PO_99__RESEND__BASE_URL=http://127.0.0.1:9
export VSE_PO_99__RESEND__LOCAL_MAILBOX=true
export VSE_PO_99__S3__ENDPOINT_URL=http://127.0.0.1:9
export VSE_PO_99__S3__PUBLIC_ORIGIN=http://media.example.org
export VSE_PO_99__SESSION__COOKIE_SECURE=false VSE_PO_99__SESSION__COOKIE_NAME=session
export VSE_PO_99__APP__RATE_LIMIT_ENABLED=true
export VSE_PO_99_TEMPORARY_DATABASE=yes
VSE_PO_99__POSTGRES__PORT=$(vse_po_99_test_compose port pg 5432 | cut -d: -f2)
VSE_PO_99__REDIS__PORT=$(vse_po_99_test_compose port redis 6379 | cut -d: -f2)
VSE_PO_99__RABBIT__PORT=$(vse_po_99_test_compose port rabbit 5672 | cut -d: -f2)
export VSE_PO_99__POSTGRES__PORT VSE_PO_99__REDIS__PORT VSE_PO_99__RABBIT__PORT
export PATH="$PWD/.venv/bin:$PATH"
alembic upgrade head
alembic downgrade base
alembic upgrade head
alembic check
vse_po_99_test_compose exec -T -e VSE_PO_99_RUNTIME_PASSWORD=local_test_only pg \
  psql -U postgres -d vse_po_99_test < scripts/grants.sql
export VSE_PO_99__POSTGRES__USER=vse_po_99
python -m pytest -q "$@"
