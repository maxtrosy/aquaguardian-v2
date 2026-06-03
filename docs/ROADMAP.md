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

---

## Próximas fases

### Fase 6: Auth real con JWT
- Password hashing (bcrypt)
- Access token + refresh token
- Expiración de sesiones configurable
- Roles: admin, user, viewer
- Protección de endpoints por rol
- Revocación de tokens

### Fase 7: Deploy ML en producción
Opciones a evaluar:
1. **PyTorch en Render** — verificar tamaño de build y cold start
2. **Servicio ML separado** — microservicio dedicado para inferencia
3. **ONNX export** — exportar modelo a ONNX, usar `onnxruntime` (~50MB vs ~900MB torch)
4. **Artifacts externos** — cargar artifacts desde S3/GCS en startup

Recomendación: evaluar ONNX primero (menor impacto en build).

### Fase 8: Frontend polish
- Visualización de anomalías en tiempo real
- Historial gráfico (Recharts)
- Panel de recomendaciones
- Estados visuales por estanque (colores)
- UX de alertas con acciones

### Fase 9: Observabilidad
- Logs estructurados (JSON) con correlation ID
- Métricas de endpoints (latencia, error rate)
- Healthchecks extendidos (DB, ML engine)
- Trazabilidad de mediciones y decisiones ML
- Alertas de sistema (no solo de agua)

### Fase 10: CI/CD avanzado
- Tests con base de datos SQLite temporal en CI
- Migraciones automáticas en deploy
- Build Docker optimizado (multi-stage)
- Pre-commit hooks (black, ruff, mypy)
- GitHub Actions pipeline completo
