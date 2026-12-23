# AquaGuardian v2

[English](README.md) · **Español**

Sistema inteligente de monitoreo de calidad de agua para estanques acuícolas.
Detecta anomalías en tiempo real usando un motor híbrido: PyTorch Autoencoder + reglas de fallback.

## URLs de producción

| Servicio | URL |
|---|---|
| Frontend | https://aquaguardian-v2.vercel.app/ |
| Backend API | https://aquaguardian-api-cz91.onrender.com |
| Swagger | https://aquaguardian-api-cz91.onrender.com/docs |
| Health | https://aquaguardian-api-cz91.onrender.com/health |

## Stack

| Capa | Tecnología |
|---|---|
| Frontend | Vite + React + TypeScript |
| Backend | FastAPI + Python 3.10+ |
| Base de datos | PostgreSQL (Neon) |
| ORM | SQLAlchemy + Alembic |
| IA | PyTorch Autoencoder (local) / Rules fallback (producción) |
| Deploy backend | Render |
| Deploy frontend | Vercel |

## Estructura del repositorio

```
aquaguardian-v2/
├── apps/
│   ├── api/          # FastAPI backend
│   └── frontend/     # React + Vite frontend
├── ml/               # Scripts de entrenamiento PyTorch
├── docs/             # Documentación técnica
├── infra/            # Docker y configuración
└── scripts/          # Scripts de utilidad
```

## Usuarios demo

| Email | Contraseña | Rol |
|---|---|---|
| admin@aquaguardian.com | aquaguardian123 | admin |
| finca@aquaguardian.com | finca12345 | user |
| tecnico@aquaguardian.com | tecnico123 | user |

Tokens demo: `dev-token-dev-admin` · `dev-token-user-finca` · `dev-token-user-tecnico`

## Correr backend local (reglas — sin dependencias ML)

```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\scripts\run_dev_rules.ps1
```

→ http://localhost:8000

## Correr backend local con PyTorch

Primero entrenar el modelo (solo una vez):

```powershell
python ml/generate_dataset.py
python ml/train.py
```

Luego:

```powershell
cd apps/api
.\scripts\run_dev_ml.ps1
```

→ http://localhost:8001 — `/ml/status` devuelve `engine: pytorch-autoencoder`

## Correr frontend local

```powershell
cd apps/frontend
npm install
npm run dev
```

→ http://localhost:5173

## Tests

```powershell
cd apps/api
.\scripts\run_tests.ps1
```

## Variables de entorno clave

Ver `apps/api/.env.example`.

| Variable | Descripción | Default |
|---|---|---|
| USE_DATABASE | true = PostgreSQL, false = memoria | false |
| DATABASE_URL | URL Neon/PostgreSQL | — |
| USE_ML_MODEL | true = PyTorch, false = reglas | false |
| ML_ARTIFACTS_DIR | Ruta artifacts entrenados | app/ml/artifacts |
| ENVIRONMENT | development / production | development |

## Estado actual del MVP

- PostgreSQL Neon conectado en producción (USE_DATABASE=true)
- Fallback en memoria disponible (USE_DATABASE=false)
- Motor PyTorch funcionando localmente (USE_ML_MODEL=true)
- Motor de reglas activo en producción (USE_ML_MODEL=false)
- 198 tests pasando
- Migraciones Alembic aplicadas

## Documentación técnica

- [Arquitectura](docs/ARCHITECTURE.md)
- [Guía de demo](docs/DEMO_GUIDE.md)
- [Modelo IA](docs/MODEL.md)
- [Deploy](docs/DEPLOY.md)
- [Auditoría de persistencia](docs/PERSISTENCE_AUDIT.md)
- [Roadmap](docs/ROADMAP.md)
