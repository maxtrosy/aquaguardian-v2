# Render Deploy

AquaGuardian backend is a FastAPI app located at `apps/api`. It deploys as a Docker Web Service.

## Steps

1. Sign in to Render.
2. Create a new Web Service.
3. Connect the GitHub repository `aquaguardian-v2`.
4. Configure the service:
   - Environment: `Docker`
   - Root Directory: `apps/api`
   - Dockerfile Path: `./Dockerfile`
   - Branch: `main`
   - Auto Deploy: `Yes`
   - Health Check Path: `/health`
5. Add environment variables:

```text
ENVIRONMENT=production
APP_NAME=AquaGuardian API
CORS_ORIGINS=https://TU-FRONTEND.vercel.app,http://localhost:5173
JWT_SECRET_KEY=<a long random value: without it the API does not start>
USE_DATABASE=true
DATABASE_URL=<the Neon connection string>
```

The full list is in [DEPLOY.md](DEPLOY.md).

6. Deploy.

Render assigns the `PORT` environment variable automatically. The Dockerfile uses it with:

```text
uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

Pending migrations are applied before the server starts.

The public backend URL will look similar to:

```text
https://aquaguardian-api.onrender.com
```

Use that URL in Vercel as:

```text
VITE_API_URL=https://aquaguardian-api.onrender.com
```
