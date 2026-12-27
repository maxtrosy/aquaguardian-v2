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
│       Detección de anomalías        │
│                                     │
│  ┌──────────────────────────────┐   │
│  │  Límites del estanque        │   │
│  │  (siempre)                   │   │
│  │  ¿el valor es malo?          │   │
│  └──────────────────────────────┘   │
│      + solo agrega avisos           │
│  ┌──────────────────────────────┐   │
│  │  Pronóstico del estanque     │   │
│  │  (con USE_ML_MODEL=true)     │   │
│  │  ¿es raro a esta hora?       │   │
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

### Modo 2: Desarrollo con el pronóstico

```
USE_DATABASE=false
USE_ML_MODEL=true
```

- No requiere instalar ni entrenar nada: los pesos están en `app/ml/forecaster.json`
- Los estanques de ejemplo empiezan con tres días de lecturas, para que tenga con qué comparar
- Engine: `rules+forecast`

### Modo 3: Producción (Render + Neon)

```
USE_DATABASE=true
DATABASE_URL=postgresql://...neon.tech/...
USE_ML_MODEL=false
ENVIRONMENT=production
```

- Datos persisten en PostgreSQL Neon
- Engine: `rules-fallback`
- Debug endpoints desactivados

### Modo 4: Producción con el pronóstico (futuro)

```
USE_DATABASE=true
USE_ML_MODEL=true
```

- Usa la misma imagen: el modelo corre en Python puro
- Antes conviene probarlo con lecturas reales. Hasta ahora solo vio datos simulados (ver [MODEL.md](MODEL.md))

## Flujo de una medición

```
POST /measurements
       │
       ▼
  get_current_user()        ← token Bearer; la cuenta se revisa en la base de datos
       │
       ▼
  require_pond(write=True)  ← 404 si no lo ve, 403 si solo puede consultarlo
       │
       ▼
  límites del estanque      ← propios → generales del dueño → de fábrica
       │
       ▼
  forecast_service.check()  ← solo si está activo: compara con el último día del estanque
       │
       ▼
  analyze_measurement()     ← límites del estanque, más lo raro que encontró el pronóstico
       │
       ▼
  una sola transacción:
    guarda la lectura
    actualiza el estanque y el dispositivo que la envió
    abre una alerta, o suma la lectura a la que ya estaba abierta
       │
       ▼
  return {measurement, analysis, alert}
       │
       ▼
  correo al dueño           ← después de responder, si la alerta es nueva o empeoró
```

Un sensor entra por `POST /edge/readings` con su clave en vez de una sesión. Lo que sigue es igual, en
`app/services/reading_service.py`: quita las repetidas, ordena por hora y analiza cada lectura con lo que
había antes de ella.

```
nodo ──LoRa──► gateway ──► ChirpStack ──HTTP──► hardware/gateway/enviar.py ──► POST /edge/readings
                                                  (cola en disco, si no hay internet)
```

La fila del estanque se bloquea durante la transacción. Así dos lecturas que llegan juntas no abren
dos alertas para el mismo problema.

## Permisos

Hay una sola regla para saber qué estanques ve una persona: los que creó y los que le asignaron.
Está en `ponds_repository.accessible_pond_ids` como subconsulta, y la usan estanques, lecturas,
alertas, dispositivos y configuración. `require_pond` en `app/core/permissions.py` la aplica en cada ruta.

## Modelos de datos (tablas PostgreSQL)

| Tabla | Descripción |
|---|---|
| `users` | Cuentas, rol, estado y fecha del último cambio de contraseña |
| `ponds` | Estanques, cada uno con su dueño |
| `pond_assignments` | Estanques compartidos con otras personas |
| `measurements` | Lecturas con su análisis, los códigos de lo que se salió (`flags`) y el sensor que las envió. NULL es "no se midió" |
| `alerts` | Alertas, con cuántas lecturas agrupan, quién las resolvió y si eran falsas |
| `recommendations` | Consejos de cada alerta |
| `devices` | Sensores de un estanque, con la huella de su clave, batería o voltaje y señal |
| `pond_settings` | Límites y notificaciones, generales o por estanque |
| `audit_logs` | Acciones de administración y de cuenta |

## Migraciones

| Revisión | Descripción |
|---|---|
| 0001 | Esquema inicial |
| 0002 | `engine` en las lecturas |
| 0003 | `is_active` en los usuarios |
| 0004 | Asignación de estanques |
| 0005 | Gestión de usuarios y auditoría |
| 0006 | Alertas agrupadas, notificaciones guardadas y cierre de sesiones |
| 0007 | Clave de cada sensor, parámetros sin medir y resultado de las alertas |

Se aplican solas al desplegar. A mano:

```powershell
cd apps/api
alembic upgrade head
```

El CI falla si los modelos y las migraciones dejan de describir la misma base de datos.
