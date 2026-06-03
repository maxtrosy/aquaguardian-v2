# AquaGuardian API

FastAPI backend for AquaGuardian v2.

The current MVP uses in-memory demo data with per-user scoping. PostgreSQL, SQLAlchemy, Alembic and PyTorch are intentionally not enabled yet.

## Install

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run Locally

```bash
python -m uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/docs
http://localhost:8000/health
http://localhost:8000/version
```

## Environment Variables

```text
ENVIRONMENT=development
APP_NAME=AquaGuardian API
CORS_ORIGINS=http://localhost:5173,http://localhost:3000,https://aquaguardian.vercel.app
MODEL_VERSION=rules-mvp-v1
```

## Render Deploy

Create a Render Docker Web Service:

- Root Directory: `apps/api`
- Dockerfile Path: `./Dockerfile`
- Health Check Path: `/health`

Render provides `PORT`; the Dockerfile already uses it.

## Notes

The backend currently stores data in memory. Data resets when the process restarts.
