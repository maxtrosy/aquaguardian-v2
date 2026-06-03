from fastapi import APIRouter, HTTPException

from app.schemas.measurement import MeasurementCreate
from app.services.anomaly_service import (
    analyze_measurement,
    get_engine_metadata,
    get_engine_status,
)


router = APIRouter(tags=["Machine Learning"])


@router.get("/ml/status", summary="Get ML engine status")
def ml_status():
    status = get_engine_status()
    return {"status": "ready", **status}


@router.get("/ml/metadata", summary="Get ML model metadata")
def ml_metadata():
    return get_engine_metadata()


@router.post("/ml/anomaly", summary="Analyze anomaly without saving measurement")
def ml_anomaly(payload: MeasurementCreate):
    oxygen = payload.oxygen if payload.oxygen is not None else payload.dissolved_oxygen
    if oxygen is None:
        raise HTTPException(status_code=422, detail="oxygen or dissolved_oxygen is required")
    data = {
        "pond_id":          payload.pond_id,
        "temperature":      payload.temperature,
        "ph":               payload.ph,
        "oxygen":           oxygen,
        "dissolved_oxygen": oxygen,
        "turbidity":        payload.turbidity,
        "nitrite":          payload.nitrite or 0.0,
        "ammonia":          payload.ammonia or 0.0,
    }
    return analyze_measurement(data)
