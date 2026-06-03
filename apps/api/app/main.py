from datetime import datetime
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.core.config import settings
from app.core.cors import configure_cors
from app.core.logging import configure_logging
from app.routes import alerts, auth, debug, devices, measurements, ml, ponds, settings as settings_routes
from app.services import data_service
from app.services.demo_store import seed_demo_data


tags_metadata = [
    {"name": "General", "description": "Health checks and basic API information."},
    {"name": "Auth", "description": "Demo authentication endpoints."},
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
        "AquaGuardian API started environment=%s storage=%s database_enabled=%s",
        settings.environment,
        data_service.storage_name(),
        settings.database_enabled,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    description="MVP API for AquaGuardian water quality monitoring.",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

configure_cors(app)

app.include_router(auth.router)
app.include_router(ponds.router)
app.include_router(measurements.router)
app.include_router(alerts.router)
app.include_router(devices.router)
app.include_router(settings_routes.router)
app.include_router(ml.router)
if settings.environment != "production":
    app.include_router(debug.router)


@app.get("/", tags=["General"], summary="API root")
def root():
    return {
        "name": settings.app_name,
        "version": "2.0.0",
        "status": "running",
        "storage": data_service.storage_name(),
        "database_enabled": settings.database_enabled,
    }


@app.get("/health", tags=["General"], summary="Health check")
def health_check():
    return {
        "status": "ok",
        "service": "aquaguardian-api",
        "version": "2.0.0",
        "environment": settings.environment,
        "storage": data_service.storage_name(),
        "database_enabled": settings.database_enabled,
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.get("/version", tags=["General"], summary="API version")
def version():
    return {
        "name": settings.app_name,
        "version": "2.0.0",
        "model_version": settings.model_version,
        "storage": data_service.storage_name(),
        "database_enabled": settings.database_enabled,
    }
