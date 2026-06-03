from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.schemas.measurement import MeasurementCreate
from app.services.anomaly_service import analyze_measurement


router = APIRouter(tags=["Machine Learning"])


@router.get("/ml/status", summary="Get ML engine status")
def ml_status():
    return {
        "status": "ready",
        "engine": "rules-mvp",
        "model_version": settings.model_version,
        "framework": "none",
        "message": "MVP rule-based anomaly engine is active. PyTorch model will be integrated next.",
    }


@router.get("/ml/metadata", summary="Get ML model metadata")
def ml_metadata():
    return {
        "model_name": "AquaGuardian Anomaly Engine",
        "model_version": settings.model_version,
        "framework": "rules",
        "threshold": 0.4,
        "input_features": [
            "temperature",
            "ph",
            "oxygen",
            "dissolved_oxygen",
            "turbidity",
            "nitrite",
            "ammonia",
        ],
        "output": [
            "score",
            "anomaly_score",
            "threshold",
            "is_anomaly",
            "severity",
            "status",
            "messages",
            "recommendations",
            "model_version",
        ],
    }


@router.post("/ml/anomaly", summary="Analyze anomaly without saving measurement")
def ml_anomaly(payload: MeasurementCreate):
    oxygen = payload.oxygen if payload.oxygen is not None else payload.dissolved_oxygen
    if oxygen is None:
        raise HTTPException(status_code=422, detail="oxygen or dissolved_oxygen is required")
    data = {
        "pond_id": payload.pond_id,
        "temperature": payload.temperature,
        "ph": payload.ph,
        "oxygen": oxygen,
        "dissolved_oxygen": oxygen,
        "turbidity": payload.turbidity,
        "nitrite": payload.nitrite or 0.0,
        "ammonia": payload.ammonia or 0.0,
    }
    return analyze_measurement(data)
