#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT=${PROJECT_ROOT:-/SAAS-ERP}
APP_DIR=${APP_DIR:-$PROJECT_ROOT/erp_saas}
cd "$APP_DIR"

python - <<'PY'
import os
import socket
import time
from urllib.parse import urlparse

url = os.environ.get("DATABASE_URL", "postgres://postgres:postgres@db:5432/erp_saas")
parsed = urlparse(url)

host = parsed.hostname or "db"
port = parsed.port or 5432
timeout = int(os.environ.get("WAIT_FOR_DB_TIMEOUT", "60"))

print(f"Waiting for database at {host}:{port}...")

deadline = None if timeout <= 0 else time.monotonic() + timeout
while True:
    with socket.socket() as sock:
        sock.settimeout(5)
        try:
            sock.connect((host, port))
        except OSError:
            if deadline is not None and time.monotonic() > deadline:
                raise SystemExit(f"Database at {host}:{port} not reachable")
            time.sleep(2)
        else:
            break

print("Database is available; running shared migrations...")
PY

python manage.py migrate_schemas --shared --noinput

exec "$@"
