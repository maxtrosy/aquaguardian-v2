# AquaGuardian v2

[![CI](https://github.com/maxtrosy/aquaguardian-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/maxtrosy/aquaguardian-v2/actions/workflows/ci.yml)

**English** · [Español](README_ES.md)

Water-quality monitoring for fish farms. A farm logs the readings of each pond, and the API raises an alert when one is abnormal.

[Open the app](https://aquaguardian-v2.vercel.app/) · [API docs (Swagger)](https://aquaguardian-api-cz91.onrender.com/docs)

The API runs on a free plan, so the first request can take about a minute.

## What is in it

- **API:** FastAPI with 51 endpoints, JWT sign-in, and access by role and by assigned pond.
- **Data:** PostgreSQL through SQLAlchemy, 10 models and 5 Alembic migrations.
- **Anomaly detection:** a rules engine and a PyTorch autoencoder behind the same endpoint. The `engine` field of each response says which one answered.
- **Web app:** React, TypeScript and Vite.
- **Tests:** 198 automated tests. GitHub Actions runs them on every change to the main branch, along with the front-end build.

## Architecture

```mermaid
flowchart LR
  W[React web app on Vercel] -->|REST| A[FastAPI on Render]
  A --> S[Services]
  S --> R[SQLAlchemy repositories]
  R --> P[(PostgreSQL on Neon)]
  S --> M[In-memory store for tests and demos]
  S --> E[Anomaly service]
  E --> L[Rules, used in production]
  E --> N[PyTorch autoencoder, local only]
```

## Limits

- Production answers with rules. The trained weights are not deployed.
- The autoencoder was trained on synthetic data with estimated ranges. It has not been validated with readings from real ponds.

## Run it locally

API with rules and no database (PowerShell):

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
.\scripts\run_tests.ps1
```

To use the autoencoder, train it once with `python ml/generate_dataset.py` and `python ml/train.py`, then start the API with `.\scripts\run_dev_ml.ps1`.

Demo users, environment variables and the full setup are in the [Spanish README](README_ES.md) and in [`apps/api/.env.example`](apps/api/.env.example).

## Documentation (in Spanish)

[Architecture](docs/ARCHITECTURE.md) · [Anomaly model](docs/MODEL.md) · [API](docs/API.md) · [Deployment](docs/DEPLOY.md) · [Observability](docs/OBSERVABILITY.md) · [Roadmap](docs/ROADMAP.md)
