# AquaGuardian Frontend

React + Vite + TypeScript frontend para AquaGuardian v2.

## URLs

- **Producción:** https://aquaguardian-v2.vercel.app/
- **Backend API:** https://aquaguardian-api-cz91.onrender.com

## Instalar y correr local

```powershell
cd apps/frontend
npm install
npm run dev
```

→ http://localhost:5173

Asegúrate de que el backend esté corriendo en `http://localhost:8000` o ajusta la variable `VITE_API_URL` en `.env`.

## Build de producción

```powershell
npm run build
```

## Variables de entorno

Ver `apps/frontend/.env.example`.

| Variable | Descripción |
|---|---|
| VITE_API_URL | URL del backend (default: http://localhost:8000) |

## Usuarios demo

| Email | Contraseña |
|---|---|
| admin@aquaguardian.com | aquaguardian123 |
| finca@aquaguardian.com | finca12345 |
| tecnico@aquaguardian.com | tecnico123 |

## Stack

- Vite 5
- React 18 + TypeScript
- Tailwind CSS
- shadcn/ui
- Recharts (gráficos)
