# AquaGuardian v2 — Auditoría de Persistencia

**Fecha:** 2026-06-03  
**Estado al momento de la auditoría:** Fase 5 — MVP

---

## Variables de entorno revisadas

| Variable | Valor en producción | Valor en desarrollo |
|---|---|---|
| USE_DATABASE | true | false |
| DATABASE_URL | postgresql://...neon.tech/... | no requerida |
| USE_ML_MODEL | false | true (opcional) |
| ENVIRONMENT | production | development |

`DATABASE_URL` **no se expone** en `/health`, `/version`, `/debug` ni en logs.

---

## Modo memoria (USE_DATABASE=false)

- Datos en RAM via `demo_store.py`
- Datos se pierden al reiniciar
- Multiusuario aislado por `user_id`
- Todos los endpoints funcionan
- Tests corren en este modo (`conftest.py` fuerza `USE_DATABASE=false`)
- Recomendado para: desarrollo local rápido y CI

---

## Modo PostgreSQL (USE_DATABASE=true)

Infraestructura existente y verificada:

- `app/db/session.py` — engine SQLAlchemy con fallback graceful
- `app/db/base.py` — Base declarativa
- `alembic/` — migraciones
- `alembic.ini` — configurado
- `scripts/seed_demo_data.py` — seed de usuarios/ponds/devices demo

Migraciones aplicadas:
```
0001_create_initial_schema   → tablas base
0002_add_engine_to_measurements → columna engine en measurements
```

---

## Resultado por recurso

### ponds ✅ Completo

- `GET /ponds` → `ponds_repository.list_ponds_by_user(db, user_id)`
- `POST /ponds` → `ponds_repository.create_pond(db, ...)`
- `PUT /ponds/{id}` → `ponds_repository.update_pond(db, ...)`
- `DELETE /ponds/{id}` → `ponds_repository.delete_pond(db, ...)`
- `GET /ponds/{id}/status` → última medición + estado del pond
- `GET /ponds/{id}/history` → `measurements_repository.list_history(db, ...)`

### measurements ✅ Completo

`POST /measurements` guarda:
- Medición con todos los parámetros físicos
- Resultado del análisis ML inline (score, is_anomaly, severity, model_version, **engine**)
- Actualiza estado del pond
- Crea alerta si `is_anomaly=true`

Columna `engine` agregada en auditoría (migración 0002).

### alerts ✅ Completo

- `GET /alerts` → `alerts_repository.list_alerts_by_user(db, user_id)`
- `GET /alerts/{pond_id}` → `alerts_repository.list_alerts_by_pond(db, ...)`
- `PATCH /alerts/{alert_id}/resolve` → `alerts_repository.resolve_alert(db, ...)`
- Recomendaciones guardadas en tabla `recommendations` asociada

### settings ✅ Completo

- `GET /settings/{pond_id}` → `settings_repository.ensure_settings(db, ...)`
- `PUT /settings/{pond_id}` → `settings_repository.update_settings(db, ...)`
- Crea settings con defaults si no existen

### auth ✅ Completo

- `POST /auth/login` → busca en DB por email/password_hash
- `GET /auth/me` → devuelve usuario autenticado
- Tokens son demo (`dev-token-{user_id}`), sin JWT real todavía

### devices ✅ Completo, salvo el historial de batería

- `GET /edge/devices` → `devices_repository.list_devices_by_user(db, user_id)` ✅
- `GET /edge/devices/{id}` → `devices_repository.get_device_by_id(db, ...)` ✅
- Registrar, editar, mover, eliminar y cambiar la clave → `sensor_service`, desde la migración 0007 ✅
- `POST /edge/readings` guarda lecturas, batería, voltaje, señal y última conexión ✅
- `GET /edge/devices/{id}/history` → **computado dinámicamente**, no tabla real ⚠️

El historial de dispositivos no tiene tabla dedicada. Se genera desde el `last_seen` + `battery` del dispositivo. No es un gap crítico para el MVP, pero debe documentarse como pendiente.

### ml_analyses ⚠️ Sin tabla separada (decisión de diseño)

Los resultados del análisis ML se guardan **inline en la tabla `measurements`** (score, is_anomaly, severity, engine, model_version). No existe una tabla `ml_analyses` separada.

Esta es una decisión válida para el MVP. Una tabla separada sería útil para:
- Guardar lo que el pronóstico esperaba de cada lectura
- Comparar resultados de diferentes engines históricos
- Auditoría de decisiones ML

Pendiente para una fase futura.

---

## Brechas encontradas y cerradas en esta auditoría

| Brecha | Acción |
|---|---|
| Columna `engine` faltaba en modelo `Measurement` | Agregada en `app/models/measurement.py` |
| Columna `engine` faltaba en migración | Creada `0002_add_engine_to_measurements.py` |
| `measurements_repository` no guardaba ni devolvía `engine` | Corregido en `create_measurement` y `measurement_to_dict` |

---

## Pendientes (no críticos para MVP)

| Pendiente | Prioridad | Fase sugerida |
|---|---|---|
| Tabla `device_history` real | Baja | Fase 8 |
| Tabla `ml_analyses` separada con vector latente | Media | Fase 7 |
| JWT real con refresh tokens | Alta | Fase 6 |
| Tests con base de datos SQLite temporal | Media | Fase 6 |

---

## Riesgos

| Riesgo | Mitigación |
|---|---|
| DATABASE_URL expuesta en logs | Logging configurado para no logguear URL ni credenciales |
| Neon fuera de línea | Fallback memoria activo; producción tiene `USE_DATABASE=true` y Neon es managed |
| Pronóstico en producción | `USE_ML_MODEL=false` en Render; se usan solo los límites |
