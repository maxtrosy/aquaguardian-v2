import sys
from datetime import datetime
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.cors import configure_cors
from app.core.logging import configure_logging
from app.core.metrics import metrics
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.routes import admin, alerts, auth, debug, devices, measurements, ml, ponds, settings as settings_routes
from app.services import data_service
from app.services.demo_store import seed_demo_data


tags_metadata = [
    {"name": "General", "description": "Health checks and basic API information."},
    {"name": "Auth", "description": "Demo authentication endpoints."},
    {"name": "Admin", "description": "Admin user, invitation and assignment management."},
    {"name": "Ponds", "description": "Pond listing, status and history."},
    {"name": "Measurements", "description": "Water quality measurements and data ingestion."},
    {"name": "Alerts", "description": "Generated alerts and alert resolution."},
    {"name": "Devices", "description": "Edge devices and sensors connected to ponds."},
    {"name": "Settings", "description": "Threshold configuration for each pond."},
    {"name": "Machine Learning", "description": "Rule-based anomaly engine metadata and predictions."},
    {"name": "Debug", "description": "Development-only helpers for inspecting demo state."},
]


configure_logging()
logger = logging.getLogger("app.main")
seed_demo_data()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "AquaGuardian API started environment=%s storage=%s database_enabled=%s version=%s git_sha=%s",
        settings.environment,
        data_service.storage_name(),
        settings.database_enabled,
        settings.app_version,
        settings.git_sha,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="MVP API for AquaGuardian water quality monitoring.",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

# ── Middleware (order matters: first added = outermost) ───────────────────────
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestIDMiddleware)
configure_cors(app)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(ponds.router)
app.include_router(measurements.router)
app.include_router(alerts.router)
app.include_router(devices.router)
app.include_router(settings_routes.router)
app.include_router(ml.router)
if settings.environment != "production":
    app.include_router(debug.router)


# ── Error handlers ────────────────────────────────────────────────────────────

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    request_id = getattr(request.state, "request_id", None)
    if exc.status_code >= 500:
        logger.error(
            "http_error status=%s path=%s request_id=%s detail=%s",
            exc.status_code, request.url.path, request_id, exc.detail,
        )
    body = {"detail": exc.detail}
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(status_code=exc.status_code, content=body)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", None)
    # jsonable_encoder makes validator-raised ValueErrors (in ctx) serializable.
    body = {"detail": jsonable_encoder(exc.errors())}
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(status_code=422, content=body)


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None)
    logger.exception(
        "unhandled_error path=%s request_id=%s exc_type=%s",
        request.url.path, request_id, type(exc).__name__,
    )
    body = {"detail": "Internal server error"}
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(status_code=500, content=body)


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", tags=["General"], summary="API root")
def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "storage": data_service.storage_name(),
        "database_enabled": settings.database_enabled,
    }


@app.get("/health", tags=["General"], summary="Liveness check — used by Render")
def health_check(request: Request):
    """
    Lightweight liveness check. Does NOT probe the database.
    Safe to use as Render's health check path.
    Always returns 200 if the process is alive.
    """
    return {
        "status": "ok",
        "service": "aquaguardian-api",
        "version": settings.app_version,
        "environment": settings.environment,
        "storage": data_service.storage_name(),
        "database_enabled": settings.database_enabled,
        "timestamp": datetime.utcnow().isoformat(),
        "request_id": getattr(request.state, "request_id", None),
    }


@app.get("/ready", tags=["General"], summary="Readiness check — verifies dependencies")
def readiness_check(request: Request):
    """
    Readiness check. Probes: database connection, ML engine, JWT config.
    Returns 503 if a critical dependency is unavailable.
    """
    checks: dict = {}
    overall_ok = True

    # ── Database check ────────────────────────────────────────────────────────
    if settings.database_enabled:
        try:
            from app.db.session import engine
            if engine is not None:
                with engine.connect() as conn:
                    conn.execute(__import__("sqlalchemy").text("SELECT 1"))
                checks["database"] = {"status": "ok", "message": "Connected"}
            else:
                checks["database"] = {"status": "error", "message": "Engine not initialized"}
                overall_ok = False
        except Exception as exc:
            checks["database"] = {"status": "error", "message": f"Connection failed: {type(exc).__name__}"}
            overall_ok = False
    else:
        checks["database"] = {"status": "skipped", "message": "USE_DATABASE=false (in-memory mode)"}

    # ── ML engine check ───────────────────────────────────────────────────────
    try:
        from app.services.anomaly_service import get_engine_status
        ml_status = get_engine_status()
        checks["ml"] = {
            "status": "ok" if ml_status["model_available"] else "fallback",
            "engine": ml_status["engine"],
            "message": ml_status["message"],
        }
    except Exception as exc:
        checks["ml"] = {"status": "error", "message": f"ML check failed: {type(exc).__name__}"}

    # ── JWT check ─────────────────────────────────────────────────────────────
    jwt_ok = bool(settings.jwt_secret_key) and settings.jwt_secret_key != "change-me-in-production"
    if settings.environment == "production" and not jwt_ok:
        checks["auth"] = {"status": "warning", "message": "JWT_SECRET_KEY is using the default insecure value"}
    else:
        checks["auth"] = {"status": "ok", "message": "JWT secret configured"}

    try:
        from app.services.email_service import is_email_configured
        email_ok = is_email_configured()
        checks["email"] = {
            "status": "ok" if email_ok else "warning",
            "message": "Email provider configured" if email_ok else "Email provider not configured; development logs links",
        }
    except Exception as exc:
        checks["email"] = {"status": "warning", "message": f"Email check failed: {type(exc).__name__}"}

    status_code = 200 if overall_ok else 503
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if overall_ok else "not_ready",
            "checks": checks,
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.get("/version", tags=["General"], summary="Build and version info")
def version(request: Request):
    """Returns build metadata. Never exposes secrets or credentials."""
    from app.services.anomaly_service import get_engine_status
    try:
        ml_info = get_engine_status()
        ml_engine = ml_info.get("engine", "unknown")
    except Exception:
        ml_engine = "unknown"

    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "git_sha": settings.git_sha,
        "build_time": settings.build_time,
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "storage": data_service.storage_name(),
        "database_enabled": settings.database_enabled,
        "ml_model_enabled": settings.use_ml_model,
        "ml_engine": ml_engine,
        "model_version": settings.model_version,
        "auth_mode": "jwt",
        "legacy_demo_login_enabled": settings.allow_demo_login,
        "request_id": getattr(request.state, "request_id", None),
    }


@app.get("/metrics/simple", tags=["General"], summary="Simple in-memory request metrics")
def simple_metrics(request: Request):
    """
    Returns basic in-memory metrics. Resets on each process restart.
    Not a replacement for Prometheus — sufficient for MVP monitoring.
    """
    snap = metrics.snapshot()
    return {
        **snap,
        "environment": settings.environment,
        "request_id": getattr(request.state, "request_id", None),
    }
