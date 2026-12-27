# Onboarding para desarrolladores — AquaGuardian v2

Guía para que un desarrollador nuevo levante el proyecto, entienda su estructura y
contribuya con seguridad. Complementa la documentación técnica de [`docs/`](docs/).

---

## 1. Estructura del repositorio

```
aquaguardian-v2/
├── apps/
│   ├── api/                  # Backend FastAPI
│   │   ├── app/
│   │   │   ├── core/         # config, cors, logging, metrics
│   │   │   ├── db/           # session / engine SQLAlchemy
│   │   │   ├── middleware/   # request_id, request_logging
│   │   │   ├── models/       # modelos SQLAlchemy
│   │   │   ├── repositories/ # acceso a datos (DB)
│   │   │   ├── routes/       # routers: auth, admin, ponds, alerts, ...
│   │   │   ├── schemas/      # modelos Pydantic
│   │   │   ├── services/     # lógica de negocio, anomaly_service, demo_store
│   │   │   ├── ml/           # pronóstico del estanque y sus pesos
│   │   │   └── main.py       # app FastAPI + routers + handlers
│   │   ├── alembic/          # migraciones
│   │   ├── scripts/          # smoke tests, run_dev_*, migraciones
│   │   ├── tests/            # tests backend (pytest)
│   │   └── .env.example      # plantilla de variables
│   └── frontend/             # React + Vite + TypeScript
│       └── src/app/          # páginas (incl. admin/)
├── ml/                       # simulador, entrenamiento y evaluación
├── docs/                     # documentación técnica
├── infra/                    # infraestructura
├── scripts/                  # utilidades a nivel repo
└── docker-compose.yml        # API + PostgreSQL
```

---

## 2. Configurar el entorno local

### Requisitos
- Python 3.10+
- Node.js 18+ y npm
- (Opcional) Docker + docker-compose
- (Opcional) PostgreSQL local o una URL de Neon

### Backend

```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # editar valores
.\scripts\run_dev_rules.ps1
```

### Frontend

```powershell
cd apps/frontend
npm install
npm run dev
```

---

## 3. Variables de entorno necesarias

Definidas en `apps/api/.env.example`. Las más relevantes:

| Variable | Descripción | Default |
|---|---|---|
| `ENVIRONMENT` | `development` / `production` | development |
| `USE_DATABASE` | `true` = PostgreSQL, `false` = memoria | false |
| `DATABASE_URL` | URL Neon/PostgreSQL | — |
| `USE_ML_MODEL` | `true` = límites y pronóstico, `false` = solo límites | false |
| `JWT_SECRET_KEY` | Secreto para firmar JWT (**requerido en prod**) | placeholder |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Expiración del token | 120 |
| `ALLOW_DEMO_LOGIN` | Habilita login demo | true |
| `CORS_ORIGINS` | Orígenes permitidos (coma-separados) | localhost + Vercel |
| `FRONTEND_URL` | Base para links de invitación/reset | http://localhost:5173 |

> `apps/api/.env` está en `.gitignore`. Nunca commitear secretos reales.

---

## 4. Flujo de desarrollo backend

1. Activar venv y correr solo con límites (`run_dev_rules.ps1`) o con pronóstico (`run_dev_ml.ps1`).
2. Editar routers en `app/routes/`, lógica en `app/services/`, datos en `app/repositories/`.
3. Si cambia el esquema: crear modelo en `app/models/` y una migración Alembic.
4. Antes de commitear: `pytest -q` con `USE_DATABASE=false`.
5. La doc OpenAPI se actualiza sola; mantener `tags` y `summary` en cada endpoint.

## 5. Flujo de desarrollo frontend

1. `npm run dev` (http://localhost:5173).
2. Páginas en `src/app/`; el área admin en `src/app/admin/`.
3. El cliente HTTP usa `axios` contra la API; configurar la base URL por entorno.
4. Antes de commitear: `npm run build` para detectar errores de TypeScript/bundling.

---

## 6. Cómo correr los tests

```powershell
cd apps/api
.\venv\Scripts\Activate.ps1
$env:USE_DATABASE="false"
pytest -q
```

Smoke tests adicionales:

```powershell
.\apps\api\scripts\smoke_api.ps1               # endpoints públicos + login + recursos
.\apps\api\scripts\smoke_auth_security.ps1     # rechazo de tokens inválidos
```

---

## 7. Cómo correr Docker

```powershell
docker-compose up --build
```

- `api` → http://localhost:8000
- `db` → PostgreSQL 16 (puerto 5432)

---

## 8. Cómo aplicar migraciones

```powershell
cd apps/api
.\venv\Scripts\Activate.ps1
$env:USE_DATABASE="true"
$env:DATABASE_URL="postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require"
alembic upgrade head
```

Crear una nueva migración:

```powershell
alembic revision -m "descripcion" --autogenerate
```

---

## 9. Auth / JWT / RBAC

- Login (`/auth/login`) valida credenciales con **bcrypt** y devuelve un **JWT** firmado
  con `JWT_SECRET_KEY` (`HS256`).
- El token se envía en `Authorization: Bearer <token>`.
- `app/routes/deps.py` resuelve el usuario actual desde el token (`get_current_user_id`).
- **RBAC**: cada rol (`admin`, `owner`, `technician`, `viewer`) define qué acciones
  puede ejecutar. Los endpoints administrativos requieren rol `admin`.
- En producción la app **no arranca** si `JWT_SECRET_KEY` es inseguro
  (ver `app/core/config.py` → `insecure_jwt_secrets`).

## 10. Permisos por estanque

- Un usuario solo accede a los estanques asignados (tabla `pond_assignments`,
  migración 0004).
- El conjunto de estanques visibles ("effective ponds") combina asignaciones explícitas
  y reglas de rol; el frontend admin lo muestra en `src/app/admin/`.
- Las consultas de estanques/mediciones/alertas se filtran por el usuario autenticado
  (ver `repositories/*_by_user`).

## 11. Detección de anomalías

- `app/services/anomaly_service.py` compara la lectura con los límites del estanque. Es lo que usa producción.
- Con `USE_ML_MODEL=true`, `forecast_service.py` la compara también con lo que el estanque debería marcar a esa hora.
- `/ml/status` dice qué está activo. Cómo funciona, resultados y entrenamiento: [docs/MODEL.md](docs/MODEL.md).

---

## 12. Deploy

### Backend (Render)
- Build desde `apps/api/`. Health check en `/health`.
- Configurar en el dashboard: `ENVIRONMENT=production`, `USE_DATABASE=true`,
  `DATABASE_URL` (Neon), `JWT_SECRET_KEY` fuerte, `CORS_ORIGINS`.
- Ver [`docs/RENDER_DEPLOY.md`](docs/RENDER_DEPLOY.md).

### Frontend (Vercel)
- Build desde `apps/frontend/` (`npm run build`, output `dist/`).
- Configurar la base URL de la API por variable de entorno.
- Ver [`docs/VERCEL_DEPLOY.md`](docs/VERCEL_DEPLOY.md).

### Base de datos (Neon)
- Ver [`docs/NEON_DATABASE.md`](docs/NEON_DATABASE.md). Aplicar migraciones tras provisionar.

---

## 13. Problemas comunes y solución

| Síntoma | Causa probable | Solución |
|---|---|---|
| App no arranca en prod con `RuntimeError JWT_SECRET_KEY` | secreto inseguro | Setear `JWT_SECRET_KEY` fuerte en Render |
| `/debug/*` devuelve 404 | comportamiento esperado en prod | usar `ENVIRONMENT=development` en local |
| CORS bloquea el frontend | origen no listado | añadir el dominio a `CORS_ORIGINS` |
| Datos no persisten | `USE_DATABASE=false` (modo memoria) | setear `USE_DATABASE=true` + `DATABASE_URL` |
| `/ml/status` dice `rules-fallback` en local | el pronóstico está apagado | `USE_ML_MODEL=true` o `run_dev_ml.ps1` |
| Con el pronóstico encendido una lectura dice `rules-fallback` | el estanque lleva menos de 48 horas con lecturas | esperar: necesita conocerlo |
| `alembic upgrade` falla | `DATABASE_URL` ausente | exportar `DATABASE_URL` antes de migrar |
| Build frontend con warning de chunk >500kB | bundle único grande | informativo; opcional code-splitting |

---

## 14. Documentación técnica relacionada

- [Arquitectura](docs/ARCHITECTURE.md) · [Modelo IA](docs/MODEL.md) · [Deploy](docs/DEPLOY.md)
- [Guía de demo](docs/DEMO_GUIDE.md) · [Admin](docs/ADMIN.md) · [API](docs/API.md)
- [Auditoría de persistencia](docs/PERSISTENCE_AUDIT.md) · [Observabilidad](docs/OBSERVABILITY.md)
- Entrega: [`ENTREGABLES.md`](ENTREGABLES.md) · [`ENTREGA_CHECKLIST.md`](ENTREGA_CHECKLIST.md)
