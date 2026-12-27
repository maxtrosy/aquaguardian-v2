from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_pond, require_write_access
from app.db.session import get_db
from app.routes.deps import CurrentUser, get_current_user
from app.schemas.alert import AlertResolve
from app.services import data_service


router = APIRouter(tags=["Alerts"])


@router.get("/alerts", summary="List all accessible alerts")
def alerts(
    pond_id: Optional[str] = Query(default=None, description="Filter by pond (must be accessible)"),
    severity: Optional[str] = Query(default=None, description="Filter by severity (low/medium/high)"),
    resolved: Optional[bool] = Query(default=None, description="Filter by resolved state"),
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    """
    Alerts of every pond the user owns or has assigned, newest first. ``pond_id``
    must be one of them (404 otherwise).
    """
    if pond_id:
        require_pond(current_user, pond_id, db)
    return data_service.list_alerts(
        current_user.id, db=db, is_admin=current_user.is_admin(),
        pond_id=pond_id, severity=severity, resolved=resolved, limit=limit,
    )


@router.get("/alerts/{pond_id}", summary="List alerts by pond")
def alerts_by_pond(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    require_pond(current_user, pond_id, db)
    return data_service.list_alerts(
        current_user.id, db=db, is_admin=current_user.is_admin(), pond_id=pond_id, limit=limit
    )


@router.patch("/alerts/{alert_id}/resolve", summary="Resolve alert")
def alerts_resolve(
    alert_id: str,
    payload: Optional[AlertResolve] = None,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    """
    ``outcome`` says how it ended: ``attended`` or ``false_alarm``. It can be corrected
    later. False alarms make the forecast more tolerant with that cause in that pond;
    the configured limits do not change.
    """
    alert = data_service.resolve_alert(
        current_user.id, alert_id, db=db, is_admin=current_user.is_admin(),
        outcome=payload.outcome if payload else None,
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
