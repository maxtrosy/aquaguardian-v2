# AquaGuardian API

FastAPI backend for AquaGuardian v2.

The API now has a progressive persistence layer:

- `USE_DATABASE=false` or missing `DATABASE_URL`: use the current in-memory `demo_store`.
- `USE_DATABASE=true` and `DATABASE_URL` present: use PostgreSQL through SQLAlchemy repositories.

Public routes remain compatible with the frontend.

## Install

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Environment Variables

```text
ENVIRONMENT=development
APP_NAME=AquaGuardian API
MODEL_VERSION=rules-mvp-v1
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,https://aquaguardian-v2.vercel.app

USE_DATABASE=false
# DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require

# ML engine (Phase 4)
USE_ML_MODEL=false
ML_ARTIFACTS_DIR=app/ml/artifacts
```

## Run Without Database

```bash
cd apps/api
set USE_DATABASE=false
python -m uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/docs
http://localhost:8000/health
http://localhost:8000/version
```

## Run With PostgreSQL

Set:

```text
USE_DATABASE=true
DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
```

Then run:

```bash
cd apps/api
alembic upgrade head
python scripts/seed_demo_data.py
python -m uvicorn app.main:app --reload
```

## Demo Users

```text
admin@aquaguardian.com / aquaguardian123
finca@aquaguardian.com / finca12345
tecnico@aquaguardian.com / tecnico123
```

Tokens stay demo-only for this phase:

```text
dev-token-dev-admin
dev-token-user-finca
dev-token-user-tecnico
```

## Run With PyTorch Autoencoder (Phase 4)

First train the model locally (requires `torch`, `numpy`, `scikit-learn`, `joblib`):

```bash
python ml/generate_dataset.py
python ml/train.py
```

Then enable the engine:

```bash
# PowerShell
cd apps/api
$env:USE_ML_MODEL="true"
python -m uvicorn app.main:app --reload

# Bash / Linux
USE_ML_MODEL=true python -m uvicorn app.main:app --reload
```

Check engine status:

```bash
GET http://localhost:8000/ml/status
```

Expected with PyTorch:

```json
{"status":"ready","engine":"pytorch-autoencoder","model_available":true,"framework":"PyTorch"}
```

Expected without artifacts (fallback):

```json
{"status":"ready","engine":"rules-fallback","model_available":false,"framework":"rules"}
```

The API never crashes regardless of model availability.

## Architecture

- `app/services/demo_store.py`: in-memory demo data and user-scoped fallback.
- `app/db/session.py`: optional SQLAlchemy engine/session, safe when no `DATABASE_URL` exists.
- `app/models/`: SQLAlchemy tables.
- `app/repositories/`: database queries.
- `app/services/data_service.py`: hybrid layer choosing memory or database.
- `app/services/anomaly_service.py`: hybrid ML/rules anomaly engine.
- `app/ml/model.py`: PyTorch autoencoder architecture (6→16→8→3→8→16→6).
- `app/ml/preprocessing.py`: feature extraction and scaling.
- `app/ml/inference.py`: inference engine with graceful degradation.
- `app/ml/artifacts/`: trained model files (not committed to git).
- `alembic/`: database migrations.
- `scripts/seed_demo_data.py`: copies demo users/data into PostgreSQL.

## Validation

```bash
cd apps/api
python -c "from app.main import app; print('OK')"
pytest -q
```

`/health` and `/version` report:

```json
{
  "storage": "database | in-memory",
  "database_enabled": true
}
```

## Tests

Tests run in memory mode by default and do not require Neon:

```bash
cd apps/api
set USE_DATABASE=false
pytest -q
```

PowerShell helper:

```powershell
cd apps/api
.\scripts\run_tests.ps1
```

The suite covers health/version, auth, pond scoping, measurement ingestion, alert resolution, devices, settings, ML anomaly analysis, multi-user isolation, and the PyTorch fallback path. Tests do not require torch or artifacts to pass.

## MVP Hardening Notes

- Pydantic validates measurement ranges, login payloads, pond text fields and settings thresholds.
- Debug endpoints are not registered when `ENVIRONMENT=production`.
- Logging uses the Python standard library and avoids passwords, tokens and database URLs.
- Rate limiting remains a later production hardening item.
