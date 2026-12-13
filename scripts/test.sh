#!/bin/bash
# Run the MCP unit tests and the Odoo workflow tests.
# The demo server is stopped while Odoo tests use the database, then started again.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== MCP unit tests =="
docker compose run --rm --no-deps --entrypoint pytest mcp -q tests --ignore=tests/test_live.py

echo "== Odoo tests =="
docker compose stop odoo mcp
docker compose run --rm --no-deps odoo \
    odoo -d "${ODOO_DB:-nexora}" \
    -u nexora_capital \
    --test-enable \
    --stop-after-init \
    --without-demo=all \
    --test-tags /nexora_capital
docker compose start odoo

echo "Waiting for Odoo health"
for _ in $(seq 1 60); do
    if docker compose exec -T odoo python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8069/web/health', timeout=5)" >/dev/null 2>&1; then
        break
    fi
    sleep 5
done
docker compose start mcp

echo "Waiting for the agent service"
for _ in $(seq 1 30); do
    if docker compose exec -T mcp python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/ready', timeout=5)" >/dev/null 2>&1; then
        break
    fi
    sleep 3
done

echo "== Live permission checks =="
docker compose run --rm --no-deps \
    -e NEXORA_LIVE=1 \
    -e ODOO_URL=http://odoo:8069 \
    -e NEXORA_API_URL=http://mcp:8080 \
    --entrypoint pytest mcp -q tests/test_live.py
