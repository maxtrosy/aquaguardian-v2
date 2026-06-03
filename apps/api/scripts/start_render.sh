#!/bin/sh
# start_render.sh
# ----------------
# Entrypoint for Render Docker deploys.
# Runs migrations first; if they fail, the server never starts.
#
# Usage (Dockerfile CMD):
#   CMD ["sh", "scripts/start_render.sh"]

set -e

echo "[start] Running database migrations..."
python scripts/run_migrations.py

echo "[start] Starting Uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
