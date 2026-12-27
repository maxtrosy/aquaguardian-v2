# AquaGuardian v2

[![CI](https://github.com/maxtrosy/aquaguardian-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/maxtrosy/aquaguardian-v2/actions/workflows/ci.yml)

**English** · [Español](README_ES.md)

Water-quality monitoring for fish farms. A farm logs the readings of each pond, and the API raises an alert when one is abnormal.

[Open the app](https://aquaguardian-v2.vercel.app/) · [API docs (Swagger)](https://aquaguardian-api-cz91.onrender.com/docs)

The API runs on a free plan, so the first request can take about a minute.

## What is in it

- **API:** FastAPI with 60 endpoints, JWT sign-in, and access by role and by assigned pond.
- **Data:** PostgreSQL through SQLAlchemy, 10 models and 7 Alembic migrations.
- **Anomaly detection:** every reading is checked against the limits of its pond. An optional forecaster, a small network trained in PyTorch and served in plain Python, also compares it with what that pond should read at that hour. The `engine` field of each response says what was used.
- **Sensors:** each device sends its readings in batches with its own key. Not tried with real hardware yet.
- **Web app:** React, TypeScript and Vite.
- **Tests:** 451 back-end tests and 12 browser tests. GitHub Actions runs them on every change to the main branch, repeats the database ones on a real PostgreSQL and builds the front end.

## Architecture

```mermaid
flowchart LR
  W[React web app on Vercel] -->|REST| A[FastAPI on Render]
  A --> S[Services]
  S --> R[SQLAlchemy repositories]
  R --> P[(PostgreSQL on Neon)]
  S --> M[In-memory store for tests and demos]
  S --> E[Anomaly service]
  E --> L[Limits, used in production]
  E --> N[Forecaster, off in production]
```

## Limits

- Production answers with the limits only. The forecaster is turned off.
- The forecaster was trained and measured on simulated ponds. It has not been validated with readings from real ponds.

## Run it locally

API with the limits and no database (PowerShell):

```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\scripts\run_dev_rules.ps1
```

It opens on http://localhost:8000. For the web app:

```powershell
cd apps/frontend
npm install
npm run dev
```

It opens on http://localhost:5173. To run the tests:

```powershell
cd apps/api
pip install -r requirements-dev.txt
.\scripts\run_tests.ps1
```

To use the forecaster, start the API with `.\scripts\run_dev_ml.ps1`. Its weights are in the repository.

Demo users, environment variables and the full setup are in the [Spanish README](README_ES.md) and in [`apps/api/.env.example`](apps/api/.env.example).

## Documentation (in Spanish)

[Architecture](docs/ARCHITECTURE.md) · [Anomaly model](docs/MODEL.md) · [API](docs/API.md) · [Deployment](docs/DEPLOY.md) · [Observability](docs/OBSERVABILITY.md) · [Roadmap](docs/ROADMAP.md)
