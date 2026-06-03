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

In production, set a strong `JWT_SECRET_KEY`. The API refuses to start with unsafe placeholders such as `change-me-in-production`, `dev-secret` or `secret`.

## Scripts de desarrollo

Los scripts detectan automáticamente si el puerto 8000 está ocupado y usan 8001.

```powershell
# Backend con PyTorch (requiere haber entrenado: python ml/train.py)
cd apps/api
.\scripts\run_dev_ml.ps1

# Backend con reglas (siempre disponible, sin torch)
cd apps/api
.\scripts\run_dev_rules.ps1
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
- `app/routes/admin.py`: admin user management, invitations, password reset and pond assignments.
- `app/services/email_service.py`: email abstraction for invitation and password reset links.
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

Production auth smoke test, after starting the API with `ENVIRONMENT=production`:

```powershell
cd apps/api
.\scripts\smoke_auth_security.ps1 -BaseUrl http://localhost:8000
```

Production pond ID normalization dry run:

```powershell
cd apps/api
python scripts/normalize_production_pond_ids.py --dry-run
```

The suite covers health/version, auth, pond scoping, measurement ingestion, alert resolution, devices, settings, ML anomaly analysis, multi-user isolation, and the PyTorch fallback path. Tests do not require torch or artifacts to pass.

## Solución de problemas comunes

### Error Errno 10048 — puerto ocupado (Windows)

Síntoma: `error while attempting to bind on address ('127.0.0.1', 8000)`

**Opción A — matar el proceso en el puerto:**
```powershell
# Ver qué proceso usa el puerto 8000
netstat -ano | findstr :8000

# Matar por PID (reemplaza XXXX con el PID real)
taskkill /PID XXXX /F
```

**Opción B — usar otro puerto directamente:**
```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

**Opción C — usar los scripts (detectan el puerto automáticamente):**
```powershell
.\scripts\run_dev_ml.ps1    # PyTorch
.\scripts\run_dev_rules.ps1  # Reglas
```

### Cómo probar los endpoints

Reemplaza `8000` por `8001` si usaste otro puerto.

```powershell
# /ml/status — ver qué engine está activo
Invoke-RestMethod http://localhost:8000/ml/status

# /ml/anomaly — medición normal
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/ml/anomaly" `
  -ContentType "application/json" `
  -Body '{"pond_id":"p1","temperature":27,"ph":7.2,"oxygen":6.8,"turbidity":18,"nitrite":0.1,"ammonia":0.1}'

# /ml/anomaly — medición crítica
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/ml/anomaly" `
  -ContentType "application/json" `
  -Body '{"pond_id":"p1","temperature":33.5,"ph":5.9,"oxygen":3.2,"turbidity":68,"nitrite":0.2,"ammonia":0.7}'

# /measurements — requiere token de usuario
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/measurements" `
  -Headers @{Authorization="Bearer dev-token-user-finca"} `
  -ContentType "application/json" `
  -Body '{"pond_id":"finca-pond-001","temperature":33.5,"ph":5.9,"oxygen":3.2,"turbidity":68,"nitrite":0.2,"ammonia":0.7}'
```

## MVP Hardening Notes

- Pydantic validates measurement ranges, login payloads, pond text fields and settings thresholds.
- Production auth never falls back to `dev-admin`; missing or invalid tokens return `401`.
- Production startup fails when `JWT_SECRET_KEY` is an unsafe placeholder.
- Debug endpoints are not registered when `ENVIRONMENT=production`.
- Logging uses the Python standard library and avoids passwords, tokens and database URLs.
- Rate limiting remains a later production hardening item.
