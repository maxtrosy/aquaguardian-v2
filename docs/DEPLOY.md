# AquaGuardian Deploy

Recommended branch for deploy preparation:

```bash
git checkout -b chore/deploy-setup
```

## Local Development

Backend:

```bash
cd apps/api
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

## Production Flow

1. Deploy the backend on Render.
2. Copy the public Render backend URL.
3. Deploy the frontend on Vercel.
4. Configure Vercel `VITE_API_URL` with the Render URL.
5. Configure Render `CORS_ORIGINS` with the Vercel URL.
6. Verify `/health`.
7. Test demo login.
8. Confirm that each user sees separate data.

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
- Future Neon database notes: `docs/NEON_DATABASE.md`
