FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/SAAS-ERP

WORKDIR /SAAS-ERP

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN sed -i 's/\r$//' entrypoint.sh && chmod +x entrypoint.sh

RUN cat <<'EOF' > /usr/local/bin/entrypoint_wrapper.sh \
    && chmod +x /usr/local/bin/entrypoint_wrapper.sh
#!/usr/bin/env bash
set -euo pipefail

TARGET=${TARGET_ENTRYPOINT:-/SAAS-ERP/entrypoint.sh}

if [ -f "$TARGET" ]; then
  # Normalize line endings in case the file was mounted from a Windows host
  sed -i 's/\r$//' "$TARGET" 2>/dev/null || true
  chmod +x "$TARGET"
  exec "$TARGET" "$@"
fi

printf 'Entrypoint %s not found\n' "$TARGET" >&2
exit 1
EOF

CMD ["gunicorn", "erp_saas.config.wsgi:application", "--bind", "0.0.0.0:8000"]
