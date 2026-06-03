# Vercel Deploy

AquaGuardian frontend is a Vite React app located at `apps/frontend`.

## Steps

1. Sign in to Vercel.
2. Import the GitHub repository `aquaguardian-v2`.
3. Configure the monorepo project:
   - Root Directory: `apps/frontend`
   - Framework Preset: `Vite`
   - Install Command: `npm install`
   - Build Command: `npm run build`
   - Output Directory: `dist`
4. Add the environment variable:

```text
VITE_API_URL=https://TU-BACKEND-RENDER.onrender.com
```

5. Enable automatic deploys from `main`.
6. Deploy.

## Important

Vercel must point to the public Render backend URL, not to `localhost`.

For local development, use:

```text
VITE_API_URL=http://localhost:8000
```

The backend CORS configuration must include the final Vercel domain, for example:

```text
CORS_ORIGINS=https://TU-FRONTEND.vercel.app,http://localhost:5173
```
