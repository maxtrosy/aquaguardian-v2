from typing import Optional
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.routes.deps import get_current_user_id
from app.schemas.measurement import MeasurementCreate
from app.services import data_service


router = APIRouter(tags=["Measurements"])
logger = logging.getLogger("app.routes.measurements")


@router.post("/measurements", summary="Create water quality measurement")
def measurements_create(payload: MeasurementCreate, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(user_id, payload.pond_id, db=db):
        raise HTTPException(status_code=404, detail="Pond not found")
    try:
        result = data_service.create_measurement(user_id, payload, db=db)
        severity = result.get("analysis", {}).get("severity")
        logger.info("measurement created user_id=%s pond_id=%s severity=%s", user_id, payload.pond_id, severity)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/data", summary="Alias: ingest measurement data")
def data_alias(payload: MeasurementCreate, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    return measurements_create(payload, user_id, db)
