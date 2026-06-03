"""
run_migrations.py
-----------------
Runs Alembic migrations safely before starting the application.

Used as Pre-deploy Command on Render, or as the first step in start_render.sh.

Behavior:
  - USE_DATABASE=false  → skips migrations, exits 0
  - USE_DATABASE=true, DATABASE_URL missing → exits 1 (fail loudly)
  - USE_DATABASE=true, DATABASE_URL present → runs `alembic upgrade head`
  - Alembic failure → exits 1 (stops Render deploy)

Security:
  - Never prints DATABASE_URL
  - Masks host/db from URL for log output
  - No credentials in source code
"""

import os
import subprocess
import sys
import urllib.parse


def _safe_url_label(url: str) -> str:
    """Return a masked version of the DB URL safe for logging."""
    try:
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "unknown"
        path = (parsed.path or "/").lstrip("/") or "unknown"
        return f"{host}/{path}"
    except Exception:
        return "<url-parse-error>"


def main() -> int:
    use_db = os.getenv("USE_DATABASE", "false").strip().lower() in ("1", "true", "yes", "on")

    if not use_db:
        print("[migrations] USE_DATABASE=false — skipping migrations.")
        return 0

    db_url = os.getenv("DATABASE_URL", "").strip()
    if not db_url:
        print("[migrations] ERROR: USE_DATABASE=true but DATABASE_URL is not set.", file=sys.stderr)
        print("[migrations] Set DATABASE_URL in Render environment variables.", file=sys.stderr)
        return 1

    label = _safe_url_label(db_url)
    print(f"[migrations] Running Alembic upgrade head → {label}")

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        capture_output=False,   # stream output directly so Render logs show progress
    )

    if result.returncode != 0:
        print(f"[migrations] ERROR: alembic upgrade head failed (exit {result.returncode})", file=sys.stderr)
        return result.returncode

    print("[migrations] Alembic upgrade head completed successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
