from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.routes.deps import get_current_user_id
from app.services import demo_store


router = APIRouter(tags=["Devices"])


@router.get("/edge/devices", summary="List edge devices")
def edge_devices(user_id: str = Depends(get_current_user_id)):
    return demo_store.get_user_store(user_id)["devices"]


@router.get("/edge/devices/{device_id}", summary="Get edge device detail")
def edge_device_detail(device_id: str, user_id: str = Depends(get_current_user_id)):
    for device in demo_store.get_user_store(user_id)["devices"]:
        if device["device_id"] == device_id:
            return device
    raise HTTPException(status_code=404, detail="Device not found")


@router.get("/edge/devices/{device_id}/history", summary="Get edge device history")
def edge_device_history(
    device_id: str,
    limit: Optional[int] = Query(default=200, ge=1, le=1000),
    user_id: str = Depends(get_current_user_id),
):
    history = demo_store.get_user_store(user_id)["device_history"]
    if device_id not in history:
        raise HTTPException(status_code=404, detail="Device not found")
    return history[device_id][:limit]


@router.get("/devices", summary="Alias: list devices")
def devices_alias(user_id: str = Depends(get_current_user_id)):
    return demo_store.get_user_store(user_id)["devices"]
