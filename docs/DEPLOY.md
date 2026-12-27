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

### Render environment variables

```text
ENVIRONMENT=production
APP_NAME=AquaGuardian API
CORS_ORIGINS=https://aquaguardian-v2.vercel.app,http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000
USE_DATABASE=true
DATABASE_URL=postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require
USE_ML_MODEL=false
JWT_SECRET_KEY=<generate with: python -c "import secrets; print(secrets.token_urlsafe(48))">
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=120
ALLOW_DEMO_LOGIN=false
ALLOW_SELF_REGISTRATION=false
CLIENT_IP_HEADER=CF-Connecting-IP
DEVICE_OFFLINE_AFTER_MINUTES=120
FRONTEND_URL=https://aquaguardian-v2.vercel.app
EMAIL_PROVIDER=resend
RESEND_API_KEY=
RESEND_EMAIL_FROM=AquaGuardian <noreply@your-domain.com>
```

SMTP alternative:

```text
EMAIL_PROVIDER=smtp
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=
```

Never commit `JWT_SECRET_KEY` to the repository. Set it only in Render's environment variables dashboard.
The API fails at startup in production if `JWT_SECRET_KEY` is empty or a known placeholder like `change-me-in-production`, `dev-secret` or `secret`.
Set `ALLOW_DEMO_LOGIN=false` in production so legacy demo tokens such as `dev-token-dev-admin` are not accepted.
`ALLOW_SELF_REGISTRATION=true` lets anyone create an `owner` account from the sign-up screen. In production it is closed by default.
`CLIENT_IP_HEADER` names the header with the caller's real IP, used to limit login attempts. The default fits Render, which receives traffic through Cloudflare. Behind another proxy, use a header the client cannot forge.
`DEVICE_OFFLINE_AFTER_MINUTES` is how long a sensor can stay silent before it shows as offline.
Configure email variables before using admin invitations or password resets in production. For Resend, `EMAIL_PROVIDER=resend`, `RESEND_API_KEY` and `RESEND_EMAIL_FROM` are required.

Never commit `DATABASE_URL` to the repository. Set it only in Render's environment variables dashboard.

### Running database migrations on Render

Migrations run automatically on every deploy via `scripts/start_render.sh`, which is the Dockerfile CMD:

```
CMD ["sh", "scripts/start_render.sh"]
```

Startup sequence:
```
[start] Running database migrations...
[migrations] Running Alembic upgrade head → <host>/<db>
INFO  [alembic.runtime.migration] Running upgrade ...
[migrations] Alembic upgrade head completed successfully.
[start] Starting Uvicorn...
```

If migrations fail, Uvicorn never starts and Render keeps the previous instance alive.

**Option A — Recommended (current setup):** Migrations run inside the container CMD.

**Option B — Render Pre-deploy Command (if available in your plan):**

In Render → Service → Settings → Pre-Deploy Command:
```
python scripts/run_migrations.py
```

This is cleaner (migrations run before the new container goes live), but requires a Render paid plan that supports Pre-deploy Commands on Docker services.

### Verifying after deploy

```bash
# Check storage and database
curl https://aquaguardian-api-cz91.onrender.com/health

# Expected:
# {"status":"ok","storage":"database","database_enabled":true}

# Check ML engine (should be rules-fallback in production)
curl https://aquaguardian-api-cz91.onrender.com/ml/status

# Check Alembic logs in Render dashboard:
# [migrations] Alembic upgrade head completed successfully.
```

## Going back to the previous version

The version before migration `0006` cannot start on a migrated database: Alembic does not find the
revision and the server never comes up. Its dependencies were not pinned either, so building that commit
again installs newer libraries that it does not support. To go back:

1. With `DATABASE_URL` pointing to Neon, and from the current code, undo the two migrations:

   ```bash
   cd apps/api
   alembic downgrade 0005_add_admin_user_management
   ```

   Readings saved with a parameter that was not measured get a 0 there. If that matters, restore the
   backup instead (a Neon branch made before the deploy, or `pg_dump -Fc`).
2. Right after, in Render, use **Rollback** on the last good deploy. It reuses the image that was already
   built. Do not redeploy the old commit. Turn off Auto-Deploy so the newer version does not come back.
3. In Vercel, use **Instant Rollback** on the previous deployment.

### First-time seed (run once manually)

After the first deploy with `USE_DATABASE=true`, seed demo data:

```powershell
cd apps/api
$env:USE_DATABASE="true"
$env:DATABASE_URL="YOUR_NEON_URL"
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
- Admin module guide: `docs/ADMIN.md`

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

Production auth smoke test:

```powershell
cd apps/api
.\scripts\smoke_auth_security.ps1 -BaseUrl https://aquaguardian-api-cz91.onrender.com
```

## One-off Pond ID Normalization

Production data created before the current demo IDs may still contain legacy pond IDs. Run this once after confirming `DATABASE_URL` points to Neon:

```text
finca-pond-001 -> pond-004
finca-pond-002 -> pond-005
tech-pond-001 -> pond-006
```

Dry run:

```bash
cd apps/api
python scripts/normalize_production_pond_ids.py --dry-run
```

Apply:

```bash
cd apps/api
python scripts/normalize_production_pond_ids.py --apply
```

The script is idempotent, uses one transaction, refuses to overwrite existing target ponds, updates all public tables with a `pond_id` column, and rolls back on failure. It can be run from Render Shell or locally with the same `DATABASE_URL`.

After applying, verify as admin:

```powershell
$API="https://aquaguardian-api-cz91.onrender.com"
Invoke-WebRequest "$API/ponds" -Headers @{ Authorization = "Bearer TU_TOKEN" }
```

Expected IDs:

```text
pond-001
pond-002
pond-003
pond-004
pond-005
pond-006
```
