# Render Deploy

AquaGuardian backend is a FastAPI app located at `apps/api`. For the MVP it runs with in-memory demo data and deploys as a Docker Web Service.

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
MODEL_VERSION=rules-mvp-v1
CORS_ORIGINS=https://TU-FRONTEND.vercel.app,http://localhost:5173
```

6. Deploy.

Render assigns the `PORT` environment variable automatically. The Dockerfile uses it with:

```text
uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

The public backend URL will look similar to:

```text
https://aquaguardian-api.onrender.com
```

Use that URL in Vercel as:

```text
VITE_API_URL=https://aquaguardian-api.onrender.com
```
