# AquaGuardian v2 — Guía de Demo

## Demo en producción (Vercel + Render + Neon)

### 1. Abrir el frontend

```
https://aquaguardian-v2.vercel.app/
```

### 2. Login con usuario demo

| Email | Contraseña |
|---|---|
| admin@aquaguardian.com | aquaguardian123 |
| finca@aquaguardian.com | finca12345 |
| tecnico@aquaguardian.com | tecnico123 |

### 3. Navegar

- Ver estanques → `/ponds`
- Ver alertas → `/alerts`
- Ver historial → `/ponds/{id}/history`

### 4. Verificar estado de producción

```powershell
Invoke-RestMethod https://aquaguardian-api-cz91.onrender.com/health
```

Respuesta esperada:
```json
{
  "status": "ok",
  "storage": "database",
  "database_enabled": true
}
```

```powershell
Invoke-RestMethod https://aquaguardian-api-cz91.onrender.com/ml/status
```

Respuesta esperada (producción usa solo los límites):
```json
{
  "status": "ready",
  "engine": "rules-fallback",
  "model_available": false
}
```

---

## Demo local con el pronóstico

### 1. Levantar el backend

```powershell
cd C:\Users\maxtr\Documents\GitHub\aquaguardian-v2\apps\api
.\scripts\run_dev_ml.ps1
```

Usa el puerto 8000, o el 8001 si está ocupado. Los estanques de ejemplo empiezan con tres días de lecturas.

### 2. Verificar que está activo

```powershell
Invoke-RestMethod http://localhost:8000/ml/status
```

Respuesta esperada:
```json
{
  "status": "ready",
  "engine": "rules+forecast",
  "model_available": true,
  "model_version": "pond-forecaster-v1"
}
```

### 3. Enviar una lectura rara que no rompe ningún límite

```powershell
$login = Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"admin@aquaguardian.com","password":"aquaguardian123"}'

$headers = @{ Authorization = "Bearer $($login.auth.access_token)" }

Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/measurements" `
  -Headers $headers `
  -ContentType "application/json" `
  -Body '{
    "pond_id": "pond-001",
    "temperature": 27.2,
    "ph": 7.35,
    "oxygen": 4.3,
    "turbidity": 18.0,
    "nitrite": 0.08,
    "ammonia": 0.1
  }'
```

El oxígeno mínimo es 4 mg/L, así que los límites no dicen nada. Esperado: `analysis.flags` incluye
`oxygen_unusual_low` y se crea la alerta "Oxígeno disuelto más bajo de lo esperado", con el rango que se
esperaba a esa hora. Según la hora de la demo, también puede avisar de la temperatura o el pH.

### 4. Enviar una lectura crítica

La misma petición con `"oxygen": 1.0`. Esperado: `severity: high` y `flags` empieza por `oxygen_low`.
Aquí deciden los límites.

### 5. Ver las alertas

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/alerts" -Headers $headers
```

---

## Puntos clave para la sustentación

1. **Los límites siempre están.** Si el pronóstico falla o el estanque es nuevo, la lectura se analiza igual con los límites.

2. **El pronóstico ve lo que los límites no.** En estanques simulados que no conocía, los límites avisaron del 42 % de las fallas y los dos juntos del 92 %, con cerca de una falsa alarma al mes. Son datos simulados: falta probarlo con lecturas reales.

3. **Producción usa solo los límites.** No es por espacio: el modelo pesa 90 KB y no necesita PyTorch. Es porque en estanques distintos a los del entrenamiento las falsas alarmas suben a unas nueve al mes.

4. **El primer modelo se descartó con números.** Era un autoencoder que no encontró ninguna anomalía que los límites no vieran. El detalle está en [MODEL.md](MODEL.md).

5. **PostgreSQL Neon está conectado.** `USE_DATABASE=true` en producción. Los datos de mediciones, alertas y estanques se persisten en la base de datos real.

6. **Multiusuario y scoping están implementados.** Cada usuario ve solo sus propios datos, tanto en modo memoria como en modo base de datos.

---

## Solución rápida — puerto ocupado (Windows)

```powershell
# Ver qué proceso usa el puerto 8000
netstat -ano | findstr :8000

# Matar proceso por PID
taskkill /PID <PID> /F

# O simplemente usar 8001 directamente
cd apps/api
$env:USE_ML_MODEL="true"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

---

## Smoke tests backend producción (PowerShell)

### A. Login admin producción

```powershell
$login = Invoke-RestMethod -Method Post `
  -Uri "https://aquaguardian-api-cz91.onrender.com/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"admin@aquaguardian.com","password":"aquaguardian123"}'

$headers = @{ Authorization = "Bearer $($login.auth.access_token)" }

# Verificar usuario
Invoke-RestMethod -Uri "https://aquaguardian-api-cz91.onrender.com/auth/me" -Headers $headers

# Ver estanques
Invoke-RestMethod -Uri "https://aquaguardian-api-cz91.onrender.com/ponds" -Headers $headers

# Ver alertas
Invoke-RestMethod -Uri "https://aquaguardian-api-cz91.onrender.com/alerts" -Headers $headers
```

### B. Login finca producción

```powershell
$login = Invoke-RestMethod -Method Post `
  -Uri "https://aquaguardian-api-cz91.onrender.com/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"finca@aquaguardian.com","password":"finca12345"}'
$headers = @{ Authorization = "Bearer $($login.auth.access_token)" }
Invoke-RestMethod -Uri "https://aquaguardian-api-cz91.onrender.com/auth/me" -Headers $headers
```

### C. Login técnico producción

```powershell
$login = Invoke-RestMethod -Method Post `
  -Uri "https://aquaguardian-api-cz91.onrender.com/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"tecnico@aquaguardian.com","password":"tecnico123"}'
$headers = @{ Authorization = "Bearer $($login.auth.access_token)" }
Invoke-RestMethod -Uri "https://aquaguardian-api-cz91.onrender.com/auth/me" -Headers $headers
```

### D. Token inválido → esperar 401

```powershell
try {
  Invoke-RestMethod -Uri "https://aquaguardian-api-cz91.onrender.com/ponds" `
    -Headers @{ Authorization = "Bearer token-invalido" }
} catch {
  Write-Host "Status: $($_.Exception.Response.StatusCode)"  # debe ser Unauthorized (401)
}
```

### E. Acción no permitida → esperar 403

```powershell
# Finca (owner) intentando eliminar un estanque → 403
$loginFinca = Invoke-RestMethod -Method Post `
  -Uri "https://aquaguardian-api-cz91.onrender.com/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"finca@aquaguardian.com","password":"finca12345"}'
$headersFinca = @{ Authorization = "Bearer $($loginFinca.auth.access_token)" }

try {
  Invoke-RestMethod -Method Delete `
    -Uri "https://aquaguardian-api-cz91.onrender.com/ponds/finca-pond-001" `
    -Headers $headersFinca
} catch {
  Write-Host "Status: $($_.Exception.Response.StatusCode)"  # debe ser Forbidden (403)
}
```

---

## Frontend role-aware (Fase 8)

### Comportamiento por rol

| Acción | admin | owner | technician | viewer |
|---|---|---|---|---|
| Ver estanques | ✅ todos | ✅ suyos | ✅ suyos | ✅ suyos |
| Crear estanque | ✅ | ✅ | ✅ | ❌ oculto |
| Eliminar estanque | ✅ | ❌ oculto | ❌ oculto | ❌ oculto |
| Resolver alerta | ✅ | ✅ | ❌ oculto | ❌ oculto |

### Manejo de errores HTTP

- **401 Unauthorized** → logout automático + redirige a login + mensaje "Tu sesión expiró."
- **403 Forbidden** → muestra mensaje "No tienes permisos..." sin cerrar sesión.

El backend es la **autoridad final** en permisos. El frontend solo oculta botones para mejorar UX.
