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

Respuesta esperada (producción usa fallback):
```json
{
  "status": "ready",
  "engine": "rules-fallback",
  "model_available": false
}
```

---

## Demo local con motor PyTorch

### 1. Entrenar el modelo (una sola vez)

```powershell
cd C:\Users\maxtr\Documents\GitHub\aquaguardian-v2
python ml/generate_dataset.py
python ml/train.py
```

### 2. Levantar backend con PyTorch

```powershell
cd apps/api
.\scripts\run_dev_ml.ps1
```

Debe mostrar en el log:
```
Checkpoint format: raw state_dict (OrderedDict)
PyTorch autoencoder loaded – threshold=1.000241
```

### 3. Verificar engine activo

```powershell
Invoke-RestMethod http://localhost:8001/ml/status
```

Respuesta esperada:
```json
{
  "status": "ready",
  "engine": "pytorch-autoencoder",
  "model_available": true,
  "model_version": "pytorch-ae-v1",
  "framework": "PyTorch"
}
```

### 4. Probar anomalía crítica

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8001/ml/anomaly" `
  -ContentType "application/json" `
  -Body '{
    "pond_id": "p1",
    "temperature": 33.5,
    "ph": 5.9,
    "oxygen": 3.2,
    "turbidity": 68.0,
    "nitrite": 0.2,
    "ammonia": 0.7
  }'
```

Esperado: `is_anomaly: true`, `severity: high`, `engine: pytorch-autoencoder`

### 5. Probar medición normal

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8001/ml/anomaly" `
  -ContentType "application/json" `
  -Body '{
    "pond_id": "p1",
    "temperature": 27.0,
    "ph": 7.2,
    "oxygen": 6.8,
    "turbidity": 18.0,
    "nitrite": 0.1,
    "ammonia": 0.1
  }'
```

Esperado: `is_anomaly: false`, `severity: normal`, `engine: pytorch-autoencoder`

### 6. Probar POST /measurements con login

```powershell
# Login
$login = Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8001/auth/login" `
  -ContentType "application/json" `
  -Body '{"email":"admin@aquaguardian.com","password":"aquaguardian123"}'

$headers = @{ Authorization = "Bearer $($login.auth.access_token)" }

# Medición crítica
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8001/measurements" `
  -Headers $headers `
  -ContentType "application/json" `
  -Body '{
    "pond_id": "pond-001",
    "temperature": 33.5,
    "ph": 5.9,
    "oxygen": 3.2,
    "turbidity": 68.0,
    "nitrite": 0.2,
    "ammonia": 0.7
  }'
```

Esperado: `analysis.engine: pytorch-autoencoder`, `alert` creada.

### 7. Ver alertas

```powershell
Invoke-RestMethod -Uri "http://localhost:8001/alerts" -Headers $headers
```

---

## Puntos clave para la sustentación

1. **El sistema tiene fallback robusto.** Si PyTorch no está disponible (sin artifacts, sin torch instalado), el sistema cae automáticamente a reglas. La API nunca crashea.

2. **El motor PyTorch funciona localmente.** Se entrenó un autoencoder (6→16→8→3→8→16→6) sobre datos sintéticos de calidad de agua. Threshold calculado en el percentil 95 del error de reconstrucción sobre datos normales.

3. **Producción se mantiene estable con reglas.** `torch` pesa ~900MB, lo que complicaría el build de Render. La decisión es pragmática: estabilidad sobre IA en producción hasta validar el build.

4. **La arquitectura permite activar PyTorch en producción** con solo cambiar `USE_ML_MODEL=true` en las env vars de Render y confirmar que el build funciona.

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
