#!/usr/bin/env bash
set -euo pipefail

for name in APP_IMAGE API_HOST VPS_HOST VPS_PORT VPS_USER VPS_SSH_KEY VPS_KNOWN_HOSTS \
  PROD_ENV FRONTEND_ORIGIN RESEND_SENDER R2_ENDPOINT R2_BUCKET R2_PUBLIC_ORIGIN GHCR_TOKEN GITHUB_ACTOR; do
  [[ -n ${!name:-} ]] || { printf 'Missing %s\n' "$name" >&2; exit 1; }
done
[[ $APP_IMAGE =~ ^ghcr\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}$ ]]
[[ $API_HOST =~ ^[a-zA-Z0-9.-]+$ && $VPS_HOST =~ ^[a-zA-Z0-9.-]+$ ]]
[[ $VPS_PORT =~ ^[0-9]+$ && $VPS_USER =~ ^[a-z_][a-z0-9_-]*$ ]]

umask 077
bundle=$(mktemp -d)
trap 'rm -rf -- "$bundle"' EXIT
printf '%s\n' "$VPS_SSH_KEY" > "$bundle/key"
printf '%s\n' "$VPS_KNOWN_HOSTS" > "$bundle/known_hosts"
cp docker-compose.prod.yml "$bundle/"
mkdir "$bundle/caddy" "$bundle/scripts"
cp caddy/{Caddyfile.prod,cloudflare.env} "$bundle/caddy/"
cp scripts/grants.sql "$bundle/scripts/"
cp scripts/deploy-vps.sh "$bundle/"
printf '%s\n' "$PROD_ENV" > "$bundle/.env.prod"
for mapping in API_HOST:API_HOST FRONTEND_ORIGIN:VSE_PO_99__APP__APP_BASE_URL \
  RESEND_SENDER:VSE_PO_99__RESEND__SENDER R2_ENDPOINT:VSE_PO_99__S3__ENDPOINT_URL \
  R2_BUCKET:VSE_PO_99__S3__BUCKET R2_PUBLIC_ORIGIN:VSE_PO_99__S3__PUBLIC_ORIGIN; do
  input=${mapping%%:*}
  value=${!input}
  [[ $value != *"'"* && $value != *$'\n'* && $value != *$'\r'* ]]
  printf "%s='%s'\n" "${mapping#*:}" "$value" >> "$bundle/.env.prod"
done
printf 'APP_IMAGE=%s\nAPP_PULL_POLICY=missing\n' "$APP_IMAGE" >> "$bundle/.env.prod"
tar -C "$bundle" -czf "$bundle/release.tar.gz" .env.prod docker-compose.prod.yml caddy scripts deploy-vps.sh

ssh_command=(
  ssh -p "$VPS_PORT" -i "$bundle/key" -o BatchMode=yes -o IdentitiesOnly=yes
  -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$bundle/known_hosts"
  -o ConnectTimeout=10 -o ServerAliveInterval=20 -o ServerAliveCountMax=3
)
{
  printf '%s\n' "$GITHUB_ACTOR" "$GHCR_TOKEN"
  cat "$bundle/release.tar.gz"
} | "${ssh_command[@]}" "$VPS_USER@$VPS_HOST" '
  set -eu
  umask 077
  root="$HOME/vse-po-99"
  mkdir -p "$root/releases"
  release=$(mktemp -d "$root/releases/release.XXXXXXXX")
  IFS= read -r ghcr_user
  IFS= read -r ghcr_token
  tar -xzf - -C "$release"
  chmod 644 "$release/caddy/Caddyfile.prod" "$release/scripts/grants.sql"
  printf "%s\n" "$ghcr_token" | bash "$release/deploy-vps.sh" "$root" "$release" "$ghcr_user"
'
