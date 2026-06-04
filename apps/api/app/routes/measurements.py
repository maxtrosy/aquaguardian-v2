from typing import Optional
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.permissions import require_write_access
from app.routes.deps import CurrentUser
from app.schemas.measurement import MeasurementCreate
from app.services import data_service


router = APIRouter(tags=["Measurements"])
logger = logging.getLogger("app.routes.measurements")


@router.post("/measurements", summary="Create water quality measurement")
def measurements_create(payload: MeasurementCreate, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    if not data_service.pond_exists(current_user.id, payload.pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    try:
        result = data_service.create_measurement(current_user.id, payload, db=db, is_admin=current_user.is_admin())
        severity = result.get("analysis", {}).get("severity")
        logger.info("measurement created user_id=%s pond_id=%s severity=%s", current_user.id, payload.pond_id, severity)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.post("/data", summary="Alias: ingest measurement data")
def data_alias(payload: MeasurementCreate, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    return measurements_create(payload, current_user, db)
