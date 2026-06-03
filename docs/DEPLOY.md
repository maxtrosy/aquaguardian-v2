# AquaGuardian Deploy

## Local Development

Backend without database:

```bash
cd apps/api
set USE_DATABASE=false
python -m uvicorn app.main:app --reload
```

Backend with PostgreSQL:

```bash
cd apps/api
set USE_DATABASE=true
set DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
alembic upgrade head
python scripts/seed_demo_data.py
python -m uvicorn app.main:app --reload
```

Frontend:

```bash
cd apps/frontend
npm install
npm run dev
```

Local frontend environment:

```text
VITE_API_URL=http://localhost:8000
```

## Render Backend

Create a Render Docker Web Service:

- Root Directory: `apps/api`
- Dockerfile Path: `./Dockerfile`
- Health Check Path: `/health`

Render environment variables:

```text
ENVIRONMENT=production
APP_NAME=AquaGuardian API
MODEL_VERSION=rules-mvp-v1
CORS_ORIGINS=https://aquaguardian-v2.vercel.app,http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000
USE_DATABASE=true
DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
```

If you want Render to stay in demo memory mode temporarily:

```text
USE_DATABASE=false
```

Do not run migrations automatically in Docker yet. Run them manually from an environment that has the same `DATABASE_URL`:

```bash
cd apps/api
alembic upgrade head
python scripts/seed_demo_data.py
```

## Vercel Frontend

Configure:

```text
VITE_API_URL=https://aquaguardian-api-cz91.onrender.com
```

## Demo Users

```text
admin@aquaguardian.com / aquaguardian123
finca@aquaguardian.com / finca12345
tecnico@aquaguardian.com / tecnico123
```

## Checks

Backend:

```bash
cd apps/api
python -c "from app.main import app; print('OK')"
pytest -q
python -m uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/health
http://localhost:8000/version
http://localhost:8000/docs
```

Frontend:

```bash
cd apps/frontend
npm install
npm run build
```

## References

- Vercel frontend guide: `docs/VERCEL_DEPLOY.md`
- Render backend guide: `docs/RENDER_DEPLOY.md`
- Neon database guide: `docs/NEON_DATABASE.md`

## Backend Tests

CI and local tests should run without Neon:

```bash
cd apps/api
set USE_DATABASE=false
pytest -q
```

The test suite forces memory mode and resets demo data between tests. Production deploys can still use:

```text
ENVIRONMENT=production
USE_DATABASE=true
DATABASE_URL=postgresql://...
```

Debug endpoints are not registered in production, so `/debug/current-user` and `/debug/store-summary` should not be available on Render.
