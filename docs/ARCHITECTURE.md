# AquaGuardian v2 — Arquitectura

## Diagrama general

```
┌─────────────────────────────────────┐
│         Frontend (Vercel)           │
│    React + Vite + TypeScript        │
│  https://aquaguardian-v2.vercel.app │
└────────────────┬────────────────────┘
                 │ REST API (JSON)
                 ▼
┌─────────────────────────────────────┐
│        Backend (Render)             │
│          FastAPI + Python           │
│  aquaguardian-api-cz91.onrender.com │
│                                     │
│  ┌─────────────────────────────┐    │
│  │        Routes Layer         │    │
│  │  /auth  /ponds  /measurements│   │
│  │  /alerts /settings /devices  │   │
│  │  /ml/status  /ml/anomaly    │    │
│  └──────────┬──────────────────┘    │
│             │                       │
│  ┌──────────▼──────────────────┐    │
│  │      Services Layer         │    │
│  │  data_service (híbrido)     │    │
│  │  anomaly_service (híbrido)  │    │
│  └──────┬───────────┬──────────┘    │
│         │           │               │
│  ┌──────▼──┐  ┌─────▼──────────┐   │
│  │  Memory │  │  Repositories  │   │
│  │  Store  │  │  (SQLAlchemy)  │   │
│  │(fallback│  │  ponds         │   │
│  │  demo)  │  │  measurements  │   │
│  └─────────┘  │  alerts        │   │
│               │  devices       │   │
│               │  settings      │   │
│               └────────┬───────┘   │
└────────────────────────│───────────┘
                         │
                         ▼
┌─────────────────────────────────────┐
│       PostgreSQL (Neon)             │
│  tablas: users, ponds, measurements │
│  alerts, devices, pond_settings     │
│  recommendations                    │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│       ML Anomaly Engine             │
│                                     │
│  ┌──────────────────────────────┐   │
│  │  PyTorch Autoencoder         │   │
│  │  (local, USE_ML_MODEL=true)  │   │
│  │  6→16→8→3→8→16→6             │   │
│  │  threshold: p95 recon error  │   │
│  └──────────────────────────────┘   │
│           ↕ fallback                │
│  ┌──────────────────────────────┐   │
│  │  Rules Engine                │   │
│  │  (producción, siempre activo)│   │
│  │  thresholds fijos por param  │   │
│  └──────────────────────────────┘   │
└─────────────────────────────────────┘
```

## Modos de operación

### Modo 1: Desarrollo con memoria (más rápido)

```
USE_DATABASE=false
USE_ML_MODEL=false
```

- Sin dependencias externas
- Datos demo en RAM (se pierden al reiniciar)
- Ideal para desarrollar y correr tests

### Modo 2: Desarrollo con PyTorch local

```
USE_DATABASE=false
USE_ML_MODEL=true
ML_ARTIFACTS_DIR=app/ml/artifacts
```

- Requiere entrenar el modelo primero (`python ml/train.py`)
- Engine: `pytorch-autoencoder`
- Puerto recomendado: 8001

### Modo 3: Producción (Render + Neon)

```
USE_DATABASE=true
DATABASE_URL=postgresql://...neon.tech/...
USE_ML_MODEL=false
ENVIRONMENT=production
```

- Datos persisten en PostgreSQL Neon
- Engine: `rules-fallback` (estable, sin dependencia de torch)
- Debug endpoints desactivados

### Modo 4: Producción con PyTorch (futuro)

```
USE_DATABASE=true
USE_ML_MODEL=true
```

- Requiere que torch esté en requirements.txt y el build de Render lo soporte
- Los artifacts deben estar disponibles en el contenedor o en storage externo

## Flujo de una medición

```
POST /measurements
       │
       ▼
  get_current_user_id()   ← token Bearer
       │
       ▼
  pond_exists(user_id, pond_id)
       │
       ▼
  analyze_measurement(data)
       ├── PyTorch engine (si disponible)
       └── Rules engine  (fallback)
       │
       ▼
  create_measurement(db)    ← guarda en PostgreSQL o memoria
       │
       ▼
  update_pond_status(db)
       │
       ▼
  create_alert(db) si is_anomaly=true
       │
       ▼
  return {measurement, analysis, alert}
```

## Modelos de datos (tablas PostgreSQL)

| Tabla | Descripción |
|---|---|
| `users` | Usuarios del sistema (id, email, rol) |
| `ponds` | Estanques por usuario |
| `measurements` | Mediciones de calidad de agua con análisis ML inline |
| `alerts` | Alertas generadas por anomalías |
| `recommendations` | Recomendaciones asociadas a alertas |
| `devices` | Dispositivos edge asociados a estanques |
| `pond_settings` | Umbrales configurables por estanque |

## Migraciones

```
alembic/versions/
  0001_create_initial_schema.py   # tablas base
  0002_add_engine_to_measurements.py  # columna engine (Phase 4)
```

Comando para aplicar:
```powershell
cd apps/api
alembic upgrade head
```
