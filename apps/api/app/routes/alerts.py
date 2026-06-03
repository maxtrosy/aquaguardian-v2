from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.routes.deps import get_current_user_id
from app.services import demo_store
from app.services.alert_service import list_alerts, list_alerts_by_pond, resolve_alert


router = APIRouter(tags=["Alerts"])


@router.get("/alerts", summary="List all alerts")
def alerts(limit: Optional[int] = Query(default=None, ge=1, le=500), user_id: str = Depends(get_current_user_id)):
    return list_alerts(user_id, limit=limit)


@router.get("/alerts/{pond_id}", summary="List alerts by pond")
def alerts_by_pond(
    pond_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=500),
    user_id: str = Depends(get_current_user_id),
):
    if pond_id not in demo_store.get_user_store(user_id)["ponds"]:
        raise HTTPException(status_code=404, detail="Pond not found")
    return list_alerts_by_pond(user_id, pond_id, limit=limit)


@router.patch("/alerts/{alert_id}/resolve", summary="Resolve alert")
def alerts_resolve(alert_id: str, user_id: str = Depends(get_current_user_id)):
    alert = resolve_alert(user_id, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert
