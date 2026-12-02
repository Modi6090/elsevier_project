#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

docker compose config --quiet
if ! docker info --format '{{.ServerVersion}}' >/dev/null; then
    printf '%s\n' 'Compose did not start. Run this script from a terminal with Docker daemon access.' >&2
    exit 1
fi

diagnostics() {
    docker compose ps -a >&2 || true
    docker compose logs --no-color --tail=40 db redis migrate api worker web >&2 || true
}

if ! docker compose up --build --wait --wait-timeout 180; then
    diagnostics
    exit 1
fi

if ! address=$(docker compose port web 3000); then
    diagnostics
    exit 1
fi

origin="http://$address"
for endpoint in /health /api/ready; do
    if ! response=$(curl --noproxy '*' --fail --silent --show-error --max-time 10 "$origin$endpoint"); then
        printf 'Startup check failed at %s%s\n' "$origin" "$endpoint" >&2
        diagnostics
        exit 1
    fi
    printf '%s %s\n' "$endpoint" "$response"
done
printf 'ResearchIQ is available at %s\n' "$origin"
