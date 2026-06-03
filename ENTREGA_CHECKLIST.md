# Checklist de entrega — AquaGuardian v2

Marca de verificación al cierre de la Fase 11 (hardening para entrega).
Última verificación: **2026-06-03**.

## Funcionalidad

- [x] Backend health OK — `/health` responde `200` con `environment: production`.
- [x] Frontend carga OK — `npm run build` genera `dist/` sin errores.
- [ ] Login demo OK — validar manualmente en https://aquaguardian-v2.vercel.app/.
- [ ] Admin users OK — listado y edición de usuarios.
- [ ] Pond assignments OK — asignar/quitar estanques a un usuario y persistir.
- [ ] Estanques OK — listado, estado e historial.
- [ ] Mediciones OK — consulta de mediciones por estanque.
- [ ] Alertas OK — listado y resolución de alertas.
- [ ] Recomendaciones OK — recomendaciones visibles en el dashboard.
- [x] Swagger OK — `/docs` responde `200`.

## Build & tests

- [x] Tests backend OK — `pytest -q` → **175 passed**.
- [x] Build frontend OK — `vite build` → built in ~7s.

## Producción / seguridad

- [ ] Variables de entorno configuradas en Render y Vercel.
- [ ] `JWT_SECRET_KEY` rotada en producción (no usar placeholders).
- [x] `/debug` bloqueado en producción — `/debug/current-user` → `404`.
- [x] CORS configurado — incluye dominio de Vercel en `CORS_ORIGINS`.
- [ ] Base de datos Neon verificada — `/ready` muestra `database: ok`.
- [ ] Últimos cambios commiteados y pusheados a `main`.

---

## Comandos de validación

### Backend

```powershell
cd apps/api
.\venv\Scripts\Activate.ps1
$env:USE_DATABASE="false"
pytest -q
```

### Frontend

```powershell
cd apps/frontend
npm run build
```

### Smoke tests

```powershell
# API en producción (o setear $env:API_BASE_URL para local)
.\apps\api\scripts\smoke_api.ps1

# Seguridad de auth (local por defecto)
.\apps\api\scripts\smoke_auth_security.ps1 -BaseUrl http://localhost:8000
```

### Producción (manual)

```powershell
curl.exe https://aquaguardian-api-cz91.onrender.com/health
curl.exe https://aquaguardian-api-cz91.onrender.com/ready
curl.exe -o NUL -w "%{http_code}\n" https://aquaguardian-api-cz91.onrender.com/debug/current-user  # esperado 404
```

---

## Estado verificado automáticamente en esta fase

| Ítem | Resultado |
|---|---|
| `pytest -q` | 175 passed |
| `import app.main` | FastAPI OK, 53 rutas |
| `npm run build` | OK (~7s) |
| `GET /health` (prod) | 200 · environment=production · database_enabled=true |
| `GET /docs` (prod) | 200 |
| `GET /debug/current-user` (prod) | 404 (debug bloqueado) |

> Los ítems sin marcar requieren validación manual en la UI / consola de Render-Vercel-Neon.
