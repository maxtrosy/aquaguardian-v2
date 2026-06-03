# AquaGuardian v2

AquaGuardian is an intelligent water quality monitoring system for ponds.

## Stack

- Frontend: Vite + React + TypeScript
- Backend: FastAPI + Python
- Database: PostgreSQL
- AI: PyTorch Autoencoder
- Deploy: Vercel + Render + Neon/Supabase

## Structure

```txt
apps/frontend   # React frontend
apps/api        # FastAPI backend
ml              # AI training and evaluation
infra           # Infrastructure files
scripts         # Utility scripts
```

## Local backend
```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Local full stack

```powershell
docker compose up --build
```
