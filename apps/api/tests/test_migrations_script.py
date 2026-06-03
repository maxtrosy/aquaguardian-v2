"""
test_migrations_script.py
--------------------------
Validates run_migrations.py behavior WITHOUT a real database.
Never connects to Neon or any real PostgreSQL.
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_migrations.py"


def _run_script(env_overrides: dict) -> subprocess.CompletedProcess:
    env = {**os.environ, **env_overrides}
    # Strip any real DATABASE_URL from the test environment
    env.pop("DATABASE_URL", None)
    env.update(env_overrides)
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True,
        text=True,
        env=env,
    )


def test_skip_when_use_database_false():
    """USE_DATABASE=false should exit 0 and print skip message."""
    result = _run_script({"USE_DATABASE": "false"})
    assert result.returncode == 0, f"stderr: {result.stderr}"
    assert "skipping" in result.stdout.lower()


def test_fail_when_use_database_true_no_url():
    """USE_DATABASE=true without DATABASE_URL should exit non-zero."""
    result = _run_script({"USE_DATABASE": "true"})
    assert result.returncode != 0
    assert "DATABASE_URL" in result.stderr


def test_skip_variants(monkeypatch):
    """All falsy USE_DATABASE values should skip."""
    for val in ("false", "0", "no", "off", "FALSE"):
        result = _run_script({"USE_DATABASE": val})
        assert result.returncode == 0, f"Failed for USE_DATABASE={val}: {result.stderr}"


def test_does_not_print_database_url():
    """Even if DATABASE_URL is set, it must not appear in stdout/stderr on skip."""
    result = _run_script({
        "USE_DATABASE": "false",
        "DATABASE_URL": "postgresql://secret:password@host/db",
    })
    assert result.returncode == 0
    assert "secret" not in result.stdout
    assert "password" not in result.stdout
    assert "secret" not in result.stderr
    assert "password" not in result.stderr
