# AquaGuardian v2 — Roadmap

## Completado

### Fase 1: MVP inicial
- FastAPI modular con routers
- Frontend React + Vite
- Modo memoria (demo_store)
- Auth demo multiusuario
- Endpoints: ponds, measurements, alerts, settings, devices

### Fase 2: Persistencia híbrida
- SQLAlchemy + Alembic
- PostgreSQL Neon conectado
- USE_DATABASE toggle
- Repositorios para todos los recursos
- Seed demo en PostgreSQL
- Deploy Render + Vercel

### Fase 3: Hardening y tests
- Validaciones Pydantic
- CORS por env vars
- Debug endpoints bloqueados en producción
- Logging estructurado
- 33 tests iniciales

### Fase 4: IA PyTorch Autoencoder
- Modelo: 6→16→8→3→8→16→6, ReLU, MSE
- Dataset sintético: 5000 normal + 1000 anomalías
- Threshold: p95 error de reconstrucción (1.000241)
- Motor híbrido: PyTorch + rules fallback
- USE_ML_MODEL toggle
- 60 tests pasando
- Scripts de entrenamiento: generate_dataset.py, train.py, evaluate.py

### Fase 5: Auditoría y documentación MVP
- Columna `engine` agregada a measurements
- Migración 0002 creada
- Documentación completa: ARCHITECTURE, DEMO_GUIDE, MODEL, PERSISTENCE_AUDIT
- README principal actualizado
- Scripts de desarrollo mejorados

### Fase 6: Cuentas y permisos
- Contraseñas con hash, sesiones JWT con expiración configurable
- Roles admin, owner, technician y viewer, con estanques asignados
- Invitaciones, registro y recuperación de contraseña
- Cambiar la contraseña o desactivar la cuenta cierra las sesiones abiertas
- Límites de intentos en inicio de sesión, registro y correos

### Fase 7: Alertas, rendimiento y CI (diciembre de 2026)
- Una alerta abierta por estanque, que agrupa las lecturas y avisa por correo
- Severidad según qué tan lejos quedó la lectura del límite
- Consultas agrupadas: `/status` y `/alerts` pasaron de una consulta por fila a 2 y 3 en total
- Migración 0006 y pruebas sobre PostgreSQL en el CI
- Pruebas de punta a punta de la interfaz en el CI

### Fase 8: Pronóstico del estanque (diciembre de 2026)
- Simulador con ciclo de día y noche, oxígeno, pH, amonio, lluvia y nueve tipos de falla
- Red neuronal que compara cada lectura con lo que el estanque debería marcar a esa hora
- Corre en Python puro: ya no hace falta PyTorch en la API
- Reemplaza al autoencoder de la fase 4, que no encontraba nada que los límites no vieran

### Fase 9: Ingesta desde sensores (diciembre de 2026)
- Clave propia por sensor, que se crea, cambia y quita desde Dispositivos
- Lotes con la hora real de cada lectura, y reintentos que no duplican
- "Sin medir" dejó de guardarse como 0, y una sonda dañada avisa
- Alertas marcadas como falsas, que hacen más tolerante el pronóstico de ese estanque
- Programa del gateway que guarda las lecturas mientras no hay internet
- Gráficas de meses completos sin perder los extremos

---

## Próximas fases

### Primer nodo real
- Probar el nodo, el gateway y el envío juntos. Hasta ahora cada pieza se probó por separado, sin radio de verdad

### Modelo con datos reales
1. **Medir las falsas alarmas** con lecturas de un estanque real antes de encenderlo en producción
2. **Reentrenar** con 4 a 8 semanas de esas lecturas
3. **Usar las alertas marcadas como falsas** al reentrenar. Ya se guardan; hoy solo ajustan la tolerancia

### Observabilidad
- Logs en JSON
- Métricas de latencia por ruta
- Alertas de sistema (no solo de agua)

### CI/CD
- Revisión de estilo y tipos (ruff, mypy, tsc)
- Límites de intentos compartidos, si la API pasa a varios procesos
