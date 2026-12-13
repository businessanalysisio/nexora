#!/bin/bash
# Dump the database and the Odoo filestore. Requires the stack to be running.
set -euo pipefail
cd "$(dirname "$0")/.."
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="${1:-./backups}"
mkdir -p "$OUT"
DB_USER="${POSTGRES_USER:-odoo}"
DB_NAME="${ODOO_DB:-nexora}"
docker compose exec -T db pg_dump -U "$DB_USER" -d "$DB_NAME" --format=custom > "${OUT}/nexora-${STAMP}.dump"
docker compose exec -T odoo tar -C /var/lib/odoo -czf - filestore > "${OUT}/filestore-${STAMP}.tar.gz"
echo "Wrote ${OUT}/nexora-${STAMP}.dump"
echo "Wrote ${OUT}/filestore-${STAMP}.tar.gz"
