from typing import Optional
import logging

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.core.permissions import require_pond, require_write_access
from app.db.session import get_db
from app.routes.deps import CurrentUser
from app.schemas.measurement import MeasurementCreate
from app.services import data_service


router = APIRouter(tags=["Measurements"])
logger = logging.getLogger("app.routes.measurements")


@router.post("/measurements", summary="Create water quality measurement")
@router.post("/data", summary="Alias: ingest measurement data")
def measurements_create(
    payload: MeasurementCreate,
    background: BackgroundTasks,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    """
    Save a reading, compare it with the limits of the pond and, if something is out
    of range, open an alert or add the reading to the one that is still open.

    ``null`` means it could not be measured. Sensors use ``POST /edge/readings`` with
    their own key instead of the session of a person.
    """
    require_pond(current_user, payload.pond_id, db, write=True)
    result = data_service.create_measurement(
        current_user.id, payload, db=db, is_admin=current_user.is_admin(), notify=background.add_task
    )
    logger.info(
        "measurement created user_id=%s pond_id=%s severity=%s",
        current_user.id, payload.pond_id, result["analysis"]["severity"],
    )
    return result
