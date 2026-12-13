#!/bin/bash
# Restore a custom-format pg_dump and a filestore archive.
# Usage: ./scripts/restore.sh backups/nexora-STAMP.dump backups/filestore-STAMP.tar.gz
set -euo pipefail
cd "$(dirname "$0")/.."
DUMP="${1:?database dump required}"
FILESTORE="${2:?filestore archive required}"
DB_USER="${POSTGRES_USER:-odoo}"
DB_NAME="${ODOO_DB:-nexora}"

echo "Stopping Odoo and the agent service before restore."
docker compose stop odoo mcp
docker compose exec -T db dropdb -U "$DB_USER" --if-exists "$DB_NAME"
docker compose exec -T db createdb -U "$DB_USER" -O "$DB_USER" "$DB_NAME"
docker compose exec -T db pg_restore -U "$DB_USER" -d "$DB_NAME" --no-owner --exit-on-error < "$DUMP"
docker compose run --rm --no-deps -T odoo bash -lc 'rm -rf /var/lib/odoo/filestore && mkdir -p /var/lib/odoo'
docker compose run --rm --no-deps -T odoo tar -C /var/lib/odoo -xzf - < "$FILESTORE"
docker compose start odoo mcp
echo "Restore finished. Odoo is starting."
