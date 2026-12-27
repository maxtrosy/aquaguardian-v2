from fastapi import APIRouter, Depends

from app.routes.deps import CurrentUser, get_current_user
from app.schemas.measurement import MeasurementCreate
from app.services.anomaly_service import analyze_measurement, get_engine_metadata, get_engine_status


router = APIRouter(tags=["Machine Learning"])


@router.get("/ml/status", summary="Get ML engine status")
def ml_status():
    return {"status": "ready", **get_engine_status()}


@router.get("/ml/metadata", summary="Get ML model metadata")
def ml_metadata():
    return get_engine_metadata()


@router.post("/ml/anomaly", summary="Analyze anomaly without saving measurement")
def ml_anomaly(payload: MeasurementCreate, current_user: CurrentUser = Depends(get_current_user)):
    """Uses the default limits, not the ones configured for a pond."""
    return analyze_measurement(payload.values())
