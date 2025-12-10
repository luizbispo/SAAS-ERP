#!/usr/bin/env bash
set -euo pipefail

# Wait for the database host:port to accept TCP connections
python - <<'PY'
import os
import socket
import time
from urllib.parse import urlparse

url = os.environ.get("DATABASE_URL", "postgres://postgres:postgres@db:5432/erp_saas")
parsed = urlparse(url)
host = parsed.hostname or "db"
port = parsed.port or 5432

deadline = time.monotonic() + 60
while True:
    with socket.socket() as sock:
        sock.settimeout(5)
        try:
            sock.connect((host, port))
        except OSError:
            if time.monotonic() > deadline:
                raise SystemExit(f"Database at {host}:{port} not reachable")
            time.sleep(2)
        else:
            break
PY

# Run shared migrations before starting the service
python manage.py migrate_schemas --shared --noinput

exec "$@"
