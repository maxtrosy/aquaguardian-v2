"""Las migraciones tienen que crear exactamente las tablas, columnas e indices de los modelos.

Se generan como SQL de PostgreSQL, sin conectarse: asi corre en cualquier maquina.
En CI, ademas, se aplican sobre un PostgreSQL de verdad.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.db.base import Base, import_models

API = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sql():
    env = {**os.environ, "DATABASE_URL": "postgresql://nadie@localhost/no_se_conecta", "USE_DATABASE": "true"}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=API, env=env, capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout


def test_same_columns(sql):
    import_models()
    created = {}
    for table, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S):
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        created[table] = {
            line.split()[0].strip('"') for line in lines
            if line.split()[0] not in ("PRIMARY", "FOREIGN", "UNIQUE", "CONSTRAINT", "CHECK")
        }
    for table, column in re.findall(r"ALTER TABLE (\w+) ADD COLUMN \"?(\w+)", sql):
        created[table].add(column)
    created.pop("alembic_version")
    assert created == {name: set(table.columns.keys()) for name, table in Base.metadata.tables.items()}


def test_same_indexes(sql):
    import_models()
    created = set(re.findall(r"CREATE (?:UNIQUE )?INDEX (\w+)", sql))
    expected = {index.name for table in Base.metadata.tables.values() for index in table.indexes}
    assert expected - created == set(), "indices del modelo que ninguna migracion crea"
    assert created - expected == set(), "indices que ya no estan en el modelo"
