# Entregables — AquaGuardian v2

Sistema inteligente de monitoreo de calidad de agua para estanques acuícolas.
Detecta anomalías en tiempo real mediante un motor híbrido: **PyTorch Autoencoder** (local)
con **fallback por reglas** (producción).

---

## 1. URLs de producción

| Servicio | URL |
|---|---|
| Frontend (Vercel) | https://aquaguardian-v2.vercel.app/ |
| Backend API (Render) | https://aquaguardian-api-cz91.onrender.com |
| Swagger / OpenAPI | https://aquaguardian-api-cz91.onrender.com/docs |
| Health check | https://aquaguardian-api-cz91.onrender.com/health |

---

## 2. Stack tecnológico

| Capa | Tecnología |
|---|---|
| Frontend | Vite + React + TypeScript |
| UI | Tailwind CSS + Radix UI + MUI + Recharts |
| Backend | FastAPI + Python 3.10+ |
| Base de datos | PostgreSQL (Neon) |
| ORM / Migraciones | SQLAlchemy + Alembic |
| Autenticación | JWT + bcrypt + RBAC |
| IA | PyTorch Autoencoder (local) / motor de reglas (producción) |
| Deploy backend | Render |
| Deploy frontend | Vercel |
| Base de datos gestionada | Neon |
| CI/CD | GitHub Actions |
| Contenedores | Docker + docker-compose (API + PostgreSQL) |

---

## 3. Funcionalidades implementadas

- Autenticación JWT con bcrypt y control de acceso por rol (RBAC).
- Permisos por estanque (un usuario solo ve los estanques a los que tiene acceso).
- Gestión administrativa de usuarios (alta, edición, activación/desactivación, invitaciones por email).
- Asignación de estanques a usuarios con persistencia en PostgreSQL.
- Listado, estado e historial de estanques.
- Ingesta y consulta de mediciones de calidad de agua.
- Generación y resolución de alertas.
- Recomendaciones derivadas de anomalías.
- Motor de detección de anomalías híbrido (PyTorch + fallback por reglas).
- Endpoints de observabilidad: `/health`, `/ready`, `/version`, `/metrics/simple`.
- Documentación OpenAPI/Swagger con tags y summaries.

---

## 4. Roles disponibles

| Rol | Descripción |
|---|---|
| `admin` | Acceso total. Gestiona usuarios y asignaciones de estanques. |
| `owner` | Propietario de estanques. |
| `technician` | Operación y lectura de estanques asignados. |
| `viewer` | Solo lectura sobre estanques asignados. |

---

## 5. Credenciales demo

> Documentadas en [`README.md`](README.md) y [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md).

| Email | Contraseña | Rol |
|---|---|---|
| admin@aquaguardian.com | aquaguardian123 | admin |
| finca@aquaguardian.com | finca12345 | user |
| tecnico@aquaguardian.com | tecnico123 | user |

---

## 6. Cómo correr el proyecto local

### Backend (motor de reglas, sin dependencias ML)

```powershell
cd apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\scripts\run_dev_rules.ps1
```

→ http://localhost:8000 · Swagger en http://localhost:8000/docs

### Backend con PyTorch (opcional)

```powershell
# Entrenar el modelo una sola vez
python ml/generate_dataset.py
python ml/train.py

cd apps/api
.\scripts\run_dev_ml.ps1
```

→ http://localhost:8001 · `/ml/status` devuelve `engine: pytorch-autoencoder`

### Frontend

```powershell
cd apps/frontend
npm install
npm run dev
```

→ http://localhost:5173

---

## 7. Cómo correr los tests

```powershell
cd apps/api
.\venv\Scripts\Activate.ps1
$env:USE_DATABASE="false"
pytest -q
```

(o usar el wrapper `.\scripts\run_tests.ps1`)

Estado actual: **175 tests backend pasando**.

---

## 8. Cómo levantar con Docker

```powershell
docker-compose up --build
```

Levanta dos servicios:
- `api` → FastAPI en http://localhost:8000
- `db` → PostgreSQL 16 en el puerto 5432

> El servicio `api` carga variables desde `apps/api/.env.example`. Para uso real,
> crear `apps/api/.env` con valores propios (ver sección 11).

---

## 9. Cómo correr migraciones

```powershell
cd apps/api
.\venv\Scripts\Activate.ps1
$env:USE_DATABASE="true"
$env:DATABASE_URL="postgresql://user:password@host.neon.tech/aquaguardian?sslmode=require"
alembic upgrade head
```

(o usar el helper `python scripts/run_migrations.py`)

Migraciones actuales (`apps/api/alembic/versions/`):

| Revisión | Descripción |
|---|---|
| 0001 | Esquema inicial |
| 0002 | `engine` en measurements |
| 0003 | `is_active` en users |
| 0004 | Asignaciones de estanques (pond_assignments) |
| 0005 | Gestión administrativa de usuarios |

---

## 10. Limitaciones conocidas

- El motor PyTorch corre **solo en entorno local**; en producción (Render) se usa el
  fallback por reglas para mantener el tamaño de build acotado (`USE_ML_MODEL=false`).
- El frontend genera un único chunk JS grande (~907 kB). Funcional, pero hay margen
  de optimización con code-splitting.
- No hay suite de tests E2E del frontend (Cypress/Playwright). Validación E2E manual
  con el checklist de entrega y los smoke scripts.
- `/metrics/simple` usa métricas en memoria que se reinician con cada restart del proceso.
- `scripts/send_test_data.ps1` está vacío (placeholder pendiente).

---

## 11. Recomendaciones de seguridad

- **`JWT_SECRET_KEY`**: en producción debe ser un secreto fuerte provisto por variable
  de entorno. La app **se niega a arrancar** en `ENVIRONMENT=production` si el valor
  está vacío o usa un placeholder conocido (ver `apps/api/app/core/config.py`).
  Generar con: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- **Endpoints `/debug`**: solo se registran cuando `ENVIRONMENT != production` y cada uno
  valida `environment == development`. Verificado en producción → `/debug/current-user`
  devuelve `404`.
- **CORS**: configurado vía `CORS_ORIGINS`; incluye el dominio de Vercel en producción.
- **Nunca** commitear secretos reales. `apps/api/.env` está en `.gitignore`; usar
  `.env.example` solo como plantilla con placeholders.
- Rotar `JWT_SECRET_KEY` y credenciales demo antes de cualquier despliegue real.
