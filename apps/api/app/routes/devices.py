from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.routes.deps import get_current_user_id
from app.services import data_service


router = APIRouter(tags=["Devices"])


@router.get("/edge/devices", summary="List edge devices")
def edge_devices(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    return data_service.list_devices(user_id, db=db)


@router.get("/edge/devices/{device_id}", summary="Get edge device detail")
def edge_device_detail(device_id: str, user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    device = data_service.get_device(user_id, device_id, db=db)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.get("/edge/devices/{device_id}/history", summary="Get edge device history")
def edge_device_history(
    device_id: str,
    limit: Optional[int] = Query(default=200, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
    db: Optional[Session] = Depends(get_db),
):
    history = data_service.get_device_history(user_id, device_id, limit=limit or 200, db=db)
    if history is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return history


@router.get("/devices", summary="Alias: list devices")
def devices_alias(user_id: str = Depends(get_current_user_id), db: Optional[Session] = Depends(get_db)):
    return data_service.list_devices(user_id, db=db)
