#!/usr/bin/env bash
set -euo pipefail
umask 077

root=${1:?release root required}
release=${2:?release directory required}
registry_user=${3:?registry user required}

exec 9>"$root/deploy.lock"
flock -w 120 9
docker info --format '{{.ServerVersion}}' >/dev/null
for pem in origin.pem origin.key aop-ca.pem; do
  [[ -s /etc/vse-po-99/caddy-tls/$pem ]] || {
    printf 'Missing TLS file %s\n' "$pem" >&2
    exit 1
  }
done

export DOCKER_CONFIG
DOCKER_CONFIG=$(mktemp -d)
trap 'rm -rf -- "$DOCKER_CONFIG"' EXIT
docker login ghcr.io --username "$registry_user" --password-stdin >/dev/null
compose() {
  docker compose -p vse-po-99 --env-file "$release/.env.prod" \
    -f "$release/docker-compose.prod.yml" "$@"
}
compose config --quiet
compose pull backend
if [[ -L $root/current ]]; then
  db_backup=$(mktemp "$root/postgres.XXXXXXXX.dump")
  if ! compose exec -T postgres sh -ec 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$db_backup"; then
    rm -f -- "$db_backup"
    exit 1
  fi
fi
compose up -d --no-build --wait --wait-timeout 180

api_host=$(sed -nE "s/^API_HOST='([a-zA-Z0-9.-]+)'$/\1/p" "$release/.env.prod")
[[ -n $api_host ]]
headers=$(mktemp "$DOCKER_CONFIG/headers.XXXXXXXX")
curl --silent --show-error --fail --retry 5 --retry-all-errors --max-time 10 \
  --dump-header "$headers" --output "$DOCKER_CONFIG/home.json" "https://$api_host/api/v1/home"
grep -Eqi '^content-type: application/json' "$headers"
grep -Eqi '^cache-control:.*no-store' "$headers"
grep -Eqi '^cf-ray:' "$headers"
if grep -Eqi '^cf-cache-status:[[:space:]]*HIT' "$headers"; then
  printf 'Cloudflare returned a cached API response\n' >&2
  exit 1
fi

if [[ -L $root/current ]]; then
  ln -sfn "$(readlink "$root/current")" "$root/previous"
fi
ln -s "$release" "$release/current-link"
mv -Tf "$release/current-link" "$root/current"
printf 'Deployment and Cloudflare smoke test passed.\n'

prune_release_images() {
  local slot image source
  for slot in current previous; do
    [[ -L $root/$slot ]] || continue
    image=$(sed -n 's/^APP_IMAGE=//p' "$root/$slot/.env.prod") || return 1
    [[ -n $image ]] || return 1
    docker image tag "$image" "vse-po-99:retained-$slot" || return 1
  done
  source=$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.source"}}' \
    vse-po-99:retained-current) || return 1
  [[ $source == https://github.com/* ]] || return 1
  docker image prune --force --filter "label=org.opencontainers.image.source=$source"
}

if ! prune_release_images; then
  printf 'Warning: Docker image cleanup did not complete.\n' >&2
fi
