#!/bin/bash
# Prepare Odoo config from the environment, initialise the database once, then serve.
set -euo pipefail
export PYTHONUNBUFFERED=1

echo "Nexora entrypoint starting"
export HOST="${HOST:-db}"
export PORT="${PORT:-5432}"
export USER="${USER:-odoo}"
export PASSWORD="${PASSWORD:-odoo}"
export ODOO_DB="${ODOO_DB:-nexora}"
export ODOO_ADMIN_PASSWD="${ODOO_ADMIN_PASSWD:-admin}"

python3 - << 'PY'
import os
from pathlib import Path

db_name = os.environ.get("ODOO_DB", "nexora")
conf = f"""[options]
addons_path = /usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons
data_dir = /var/lib/odoo
admin_passwd = {os.environ.get("ODOO_ADMIN_PASSWD", "admin")}
db_host = {os.environ.get("HOST", "db")}
db_port = {os.environ.get("PORT", "5432")}
db_user = {os.environ.get("USER", "odoo")}
db_password = {os.environ.get("PASSWORD", "odoo")}
db_name = {db_name}
dbfilter = ^{db_name}$
list_db = False
proxy_mode = True
without_demo = all
http_interface = 0.0.0.0
http_port = 8069
limit_time_cpu = 900
limit_time_real = 1800
limit_memory_soft = 2147483648
limit_memory_hard = 2684354560
max_cron_threads = 1
workers = 0
log_level = info
"""
Path("/tmp/odoo.conf").write_text(conf)
PY

export ODOO_RC=/tmp/odoo.conf

python3 /usr/local/bin/wait-for-psql.py \
    --db_host "$HOST" \
    --db_port "$PORT" \
    --db_user "$USER" \
    --db_password "$PASSWORD" \
    --timeout=90

if [ "${1:-serve}" != "serve" ]; then
    exec "$@"
fi

MARKER=/var/lib/odoo/.nexora-initialized
if [ ! -f "$MARKER" ]; then
    echo "Initialising Nexora database ${ODOO_DB} (first start installs Odoo and the sample data)."
    odoo -d "$ODOO_DB" \
        -i crm,sale_management,project,nexora_capital \
        --without-demo=all \
        --stop-after-init
    touch "$MARKER"
fi

exec odoo -d "$ODOO_DB"
