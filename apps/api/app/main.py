import sys
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware

from app.core import clock
from app.core.config import settings
from app.core.errors import RequestError
from app.core.cors import configure_cors
from app.core.logging import configure_logging
from app.core.metrics import metrics
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.request_logging import RequestLoggingMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routes import admin, alerts, auth, debug, devices, measurements, ml, ponds, settings as settings_routes
from app.db import session as db_session
from app.services import data_service
from app.services.anomaly_service import get_engine_status
from app.services.demo_store import seed_demo_data
from app.services.email_service import is_email_configured


tags_metadata = [
    {"name": "General", "description": "Health checks and basic API information."},
    {"name": "Auth", "description": "Login, registration, invitations and passwords."},
    {"name": "Admin", "description": "Admin user, invitation and assignment management."},
    {"name": "Ponds", "description": "Pond listing, status and history."},
    {"name": "Measurements", "description": "Water quality measurements and data ingestion."},
    {"name": "Alerts", "description": "Generated alerts and alert resolution."},
    {"name": "Devices", "description": "Edge devices and sensors connected to ponds."},
    {"name": "Settings", "description": "Threshold configuration for each pond."},
    {"name": "Machine Learning", "description": "Anomaly engine status, metadata and predictions."},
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

# ── Middleware (order matters: last added = outermost) ────────────────────────
# The logging one also builds the 500 responses, so everything that adds headers
# to a response (CORS included) has to wrap it.
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
configure_cors(app)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestIDMiddleware)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(ponds.router)
app.include_router(measurements.router)
app.include_router(alerts.router)
app.include_router(devices.router)
app.include_router(settings_routes.router)
app.include_router(ml.router)
if not settings.is_production:
    app.include_router(debug.router)


# ── Error handlers ────────────────────────────────────────────────────────────

def _error(request: Request, status_code: int, detail, headers=None) -> JSONResponse:
    body = {"detail": detail}
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        body["request_id"] = request_id
    return JSONResponse(status_code=status_code, content=body, headers=headers)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code >= 500:
        logger.error(
            "http_error status=%s path=%s request_id=%s detail=%s",
            exc.status_code, request.url.path, getattr(request.state, "request_id", None), exc.detail,
        )
    return _error(request, exc.status_code, exc.detail, headers=exc.headers)


@app.exception_handler(RequestError)
async def request_error_handler(request: Request, exc: RequestError):
    return _error(request, exc.status_code, str(exc))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Pydantic also returns the value it received: it could be a password, or a NaN
    # that JSON cannot represent.
    detail = [{key: error[key] for key in ("type", "loc", "msg")} for error in exc.errors()]
    return _error(request, 422, detail)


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
        "timestamp": clock.iso(clock.utc_now()),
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

    if not settings.database_enabled:
        checks["database"] = {"status": "skipped", "message": "USE_DATABASE=false (in-memory mode)"}
    elif db_session.engine is None:
        checks["database"] = {"status": "error", "message": "Engine not initialized"}
        overall_ok = False
    else:
        try:
            with db_session.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            checks["database"] = {"status": "ok", "message": "Connected"}
        except Exception as exc:  # noqa: BLE001
            checks["database"] = {"status": "error", "message": f"Connection failed: {type(exc).__name__}"}
            overall_ok = False

    ml_status = get_engine_status()
    checks["ml"] = {
        "status": "ok" if ml_status["model_available"] else "fallback",
        "engine": ml_status["engine"],
        "message": ml_status["message"],
    }

    # En produccion la API ni siquiera arranca con una clave insegura (ver config.py).
    if settings.has_insecure_jwt_secret:
        checks["auth"] = {"status": "warning", "message": "JWT_SECRET_KEY is using a default insecure value"}
    else:
        checks["auth"] = {"status": "ok", "message": "JWT secret configured"}

    if is_email_configured():
        checks["email"] = {"status": "ok", "message": "Email provider configured"}
    else:
        checks["email"] = {
            "status": "warning", "message": "Email provider not configured; development logs links",
        }

    status_code = 200 if overall_ok else 503
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if overall_ok else "not_ready",
            "checks": checks,
            "timestamp": clock.iso(clock.utc_now()),
            "request_id": getattr(request.state, "request_id", None),
        },
    )


@app.get("/version", tags=["General"], summary="Build and version info")
def version(request: Request):
    """Returns build metadata. Never exposes secrets or credentials."""
    ml_status = get_engine_status()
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
        "ml_engine": ml_status["engine"],
        "model_version": ml_status["model_version"],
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
