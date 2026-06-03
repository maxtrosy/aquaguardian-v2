from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_write_access
from app.db.session import get_db
from app.routes.deps import get_current_user_id, get_current_user, CurrentUser
from app.services import data_service


router = APIRouter(tags=["Alerts"])


@router.get("/alerts", summary="List all alerts")
def alerts(
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    return data_service.list_alerts(user_id, limit=limit, db=db)


@router.get("/alerts/{pond_id}", summary="List alerts by pond")
def alerts_by_pond(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    if not data_service.pond_exists(current_user.id, pond_id, db=db, is_admin=current_user.is_admin()):
        raise HTTPException(status_code=404, detail="Pond not found")
    return data_service.list_alerts_by_pond(current_user.id, pond_id, limit=limit, db=db, is_admin=current_user.is_admin())


@router.patch("/alerts/{alert_id}/resolve", summary="Resolve alert")
def alerts_resolve(alert_id: str, current_user: CurrentUser = Depends(require_write_access), db: Optional[Session] = Depends(get_db)):
    alert = data_service.resolve_alert(current_user.id, alert_id, db=db)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
