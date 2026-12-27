# AquaGuardian API

FastAPI backend for AquaGuardian v2. Needs Python 3.11 or later.

The API now has a progressive persistence layer:

- `USE_DATABASE=false` or missing `DATABASE_URL`: use the current in-memory `demo_store`.
- `USE_DATABASE=true` and `DATABASE_URL` present: use PostgreSQL through SQLAlchemy repositories.

Public routes remain compatible with the frontend.

## Install

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements-dev.txt
```

| File | For |
|---|---|
| `requirements.txt` | Running the API. This is what production installs, with fixed versions |
| `requirements-dev.txt` | The above plus the test tools |
| `ml/requirements.txt` | Training the model (at the root of the repository). The API does not need it |

## Environment Variables

```text
ENVIRONMENT=development
APP_NAME=AquaGuardian API
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,https://aquaguardian-v2.vercel.app

USE_DATABASE=false
# DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require

# true: adds the pond forecast to the limits
USE_ML_MODEL=false
```

The full list is in [docs/DEPLOY.md](../../docs/DEPLOY.md). In production, set a strong `JWT_SECRET_KEY`. The API refuses to start with unsafe placeholders such as `change-me-in-production`, `dev-secret` or `secret`.

## Scripts de desarrollo

Los scripts detectan automáticamente si el puerto 8000 está ocupado y usan 8001.

```powershell
# Backend con límites y pronóstico
cd apps/api
.\scripts\run_dev_ml.ps1

# Backend solo con límites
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

These fixed tokens only work on a local API in memory mode:

```text
dev-token-dev-admin
dev-token-user-finca
dev-token-user-tecnico
```

## Run With The Pond Forecast

Nothing else to install or train: the weights are in the repository.

```bash
# PowerShell
cd apps/api
.\scripts\run_dev_ml.ps1

# Bash / Linux
USE_ML_MODEL=true python -m uvicorn app.main:app --reload
```

`GET /ml/status` then answers:

```json
{"status":"ready","engine":"rules+forecast","model_available":true,"model_version":"pond-forecaster-v1"}
```

It says nothing about a pond until it has 48 hours of readings. Until then, and whenever it fails, the limits
decide alone. How it works and how well: [docs/MODEL.md](../../docs/MODEL.md).

## Architecture

- `app/services/demo_store.py`: in-memory demo data and user-scoped fallback.
- `app/db/session.py`: optional SQLAlchemy engine/session, safe when no `DATABASE_URL` exists.
- `app/models/`: SQLAlchemy tables.
- `app/repositories/`: database queries. They never commit: the service does, once everything worked.
- `app/services/data_service.py`: hybrid layer choosing memory or database.
- `app/routes/admin.py`: admin user management, invitations, password reset and pond assignments.
- `app/services/email_service.py`: email abstraction for invitation and password reset links.
- `app/services/anomaly_service.py`: compares a reading with the limits of its pond and adds what the forecast found.
- `app/services/reading_service.py`: saves readings, one or many, late or repeated, with their analysis and alert.
- `app/services/sensor_service.py`: sensors, their keys and what they upload.
- `app/services/series_service.py`: thins out long periods for a chart without losing the extremes.
- `app/services/forecast_service.py`: what the forecast has to say about a reading, in words.
- `app/core/permissions.py`: who can see and change each pond.
- `app/core/rate_limit.py`: limits on login, registration and emails.
- `app/ml/features.py`: what the forecast looks at in the history of a pond. Training uses it too.
- `app/ml/forecaster.py`: the forecast, in plain Python.
- `app/ml/forecaster.json`: its weights, written by `ml/train.py`.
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

The database paths run on a temporary SQLite. To run them on PostgreSQL too, with the five
concurrency tests that only make sense there, point `TEST_DATABASE_URL` to an empty database.
The tests delete every row in it, so never use one with real data:

```bash
alembic upgrade head
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/aquaguardian_test pytest -q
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

The suite covers auth and closed accounts, pond access, measurements, grouped alerts and their emails, sensors and their keys, the gateway program, settings, rate limits, security headers, migrations against models, and the pond forecast. Tests do not require PyTorch to pass.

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
.\scripts\run_dev_ml.ps1    # Límites y pronóstico
.\scripts\run_dev_rules.ps1  # Solo límites
```

### Cómo probar los endpoints

Reemplaza `8000` por `8001` si usaste otro puerto.

```powershell
# /ml/status — ver qué engine está activo
Invoke-RestMethod http://localhost:8000/ml/status

# Las siguientes rutas necesitan una sesión, salvo en local con la API en memoria
$login = Invoke-RestMethod -Method Post -Uri "http://localhost:8000/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"finca@aquaguardian.com","password":"finca12345"}'
$sesion = @{ Authorization = "Bearer $($login.auth.access_token)" }

# /ml/anomaly — medición normal
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/ml/anomaly" `
  -Headers $sesion `
  -ContentType "application/json" `
  -Body '{"pond_id":"p1","temperature":27,"ph":7.2,"oxygen":6.8,"turbidity":18,"nitrite":0.1,"ammonia":0.1}'

# /ml/anomaly — medición crítica
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/ml/anomaly" `
  -Headers $sesion `
  -ContentType "application/json" `
  -Body '{"pond_id":"p1","temperature":33.5,"ph":5.9,"oxygen":3.2,"turbidity":68,"nitrite":0.2,"ammonia":0.7}'

# /measurements
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/measurements" `
  -Headers $sesion `
  -ContentType "application/json" `
  -Body '{"pond_id":"pond-004","temperature":33.5,"ph":5.9,"oxygen":3.2,"turbidity":68,"nitrite":0.2,"ammonia":0.7}'
```

## MVP Hardening Notes

- Pydantic validates measurement ranges, login payloads, pond text fields and settings thresholds.
- Production auth never falls back to `dev-admin`; missing or invalid tokens return `401`.
- Production startup fails when `JWT_SECRET_KEY` is an unsafe placeholder.
- Debug endpoints are not registered when `ENVIRONMENT=production`.
- Logging uses the Python standard library and avoids passwords, tokens and database URLs.
- Login, registration, password reset and emails are rate limited. See [docs/API.md](../../docs/API.md).
