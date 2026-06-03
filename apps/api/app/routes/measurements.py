from fastapi import APIRouter, Depends, HTTPException

from app.routes.deps import get_current_user_id
from app.schemas.measurement import MeasurementCreate
from app.services import demo_store
from app.services.pond_service import create_measurement


router = APIRouter(tags=["Measurements"])


@router.post("/measurements", summary="Create water quality measurement")
def measurements_create(payload: MeasurementCreate, user_id: str = Depends(get_current_user_id)):
    if payload.pond_id not in demo_store.get_user_store(user_id)["ponds"]:
        raise HTTPException(status_code=404, detail="Pond not found")
    try:
        return create_measurement(user_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/data", summary="Alias: ingest measurement data")
def data_alias(payload: MeasurementCreate, user_id: str = Depends(get_current_user_id)):
    return measurements_create(payload, user_id)
