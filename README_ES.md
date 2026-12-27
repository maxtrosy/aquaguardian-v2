# AquaGuardian v2

[English](README.md) · **Español**

Sistema inteligente de monitoreo de calidad de agua para estanques acuícolas.
Compara cada lectura con los límites de su estanque y avisa cuando algo se sale. También puede comparar cada lectura con lo que ese estanque debería marcar a esa hora, y avisar de un cambio raro antes de que rompa un límite.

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
| Backend | FastAPI + Python 3.11+ |
| Base de datos | PostgreSQL (Neon) |
| ORM | SQLAlchemy + Alembic |
| IA | Red neuronal que pronostica cada estanque, entrenada en PyTorch con datos simulados (opcional; producción usa solo los límites) |
| Deploy backend | Render |
| Deploy frontend | Vercel |

## Estructura del repositorio

```
aquaguardian-v2/
├── apps/
│   ├── api/          # FastAPI backend
│   └── frontend/     # React + Vite frontend
├── ml/               # Simulador, entrenamiento y evaluación del modelo
├── hardware/         # Nodo LoRaWAN y programa del gateway
├── docs/             # Documentación técnica
├── infra/            # Docker y configuración
└── scripts/          # Scripts de utilidad
```

## Usuarios demo

| Email | Contraseña | Rol |
|---|---|---|
| admin@aquaguardian.com | aquaguardian123 | admin |
| finca@aquaguardian.com | finca12345 | owner |
| tecnico@aquaguardian.com | tecnico123 | technician |

Solo en local y con la API en memoria también sirven los tokens fijos `dev-token-dev-admin`, `dev-token-user-finca` y `dev-token-user-tecnico`.

## Correr backend local

```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\scripts\run_dev_rules.ps1
```

→ http://localhost:8000

## Correr backend local con el pronóstico

No necesita instalar nada más: los pesos del modelo ya están en el repositorio.

```powershell
cd apps/api
.\scripts\run_dev_ml.ps1
```

→ `/ml/status` devuelve `engine: rules+forecast`. Cómo funciona y qué tan bien: [docs/MODEL.md](docs/MODEL.md).

## Correr frontend local

```powershell
cd apps/frontend
npm install
npm run dev
```

→ http://localhost:5173

## Tests

```powershell
# Backend: no necesita PostgreSQL ni PyTorch
cd apps/api
pip install -r requirements-dev.txt
.\scripts\run_tests.ps1

# Interfaz: necesita la API corriendo en http://localhost:8000
cd apps/frontend
npx playwright install chromium
npm run test:e2e
```

En cada pull request el CI corre las pruebas del backend, las repite contra un PostgreSQL real
después de aplicar y deshacer las migraciones, compila la interfaz y corre las pruebas de punta a punta.

## Variables de entorno clave

| Variable | Descripción | Default |
|---|---|---|
| USE_DATABASE | true = PostgreSQL, false = memoria | false |
| DATABASE_URL | URL Neon/PostgreSQL | — |
| USE_ML_MODEL | true = límites y pronóstico, false = solo límites | false |
| ENVIRONMENT | development / production | development |
| JWT_SECRET_KEY | Firma de las sesiones. En producción es obligatoria | — |
| ALLOW_SELF_REGISTRATION | Permite crear cuentas desde la pantalla de registro | true en local, false en producción |
| CLIENT_IP_HEADER | Cabecera con la IP real de quien llama, para limitar intentos | CF-Connecting-IP en producción |
| DEVICE_OFFLINE_AFTER_MINUTES | Minutos sin reportar para mostrar un sensor sin conexión | 120 |

La lista completa está en [docs/DEPLOY.md](docs/DEPLOY.md).

## Estado actual del MVP

- PostgreSQL Neon conectado en producción (USE_DATABASE=true)
- Fallback en memoria disponible (USE_DATABASE=false)
- Producción usa solo los límites (USE_ML_MODEL=false)
- El pronóstico funciona en local y se entrenó con datos simulados; falta probarlo con datos reales
- Migraciones Alembic aplicadas en cada despliegue
- Los sensores envían lecturas con su propia clave. Falta probarlo con un nodo real

## Documentación técnica

- [Arquitectura](docs/ARCHITECTURE.md)
- [API](docs/API.md)
- [Guía de demo](docs/DEMO_GUIDE.md)
- [Modelo IA](docs/MODEL.md)
- [Hardware y gateway](docs/HARDWARE_LORAWAN.md)
- [Deploy](docs/DEPLOY.md)
- [Auditoría de persistencia](docs/PERSISTENCE_AUDIT.md)
- [Roadmap](docs/ROADMAP.md)
