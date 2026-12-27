import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core import rate_limit
from app.core.errors import NotFound
from app.core.permissions import require_write_access
from app.db.session import get_db
from app.routes.deps import CurrentUser, get_current_user
from app.schemas.device import DeviceCreate, DeviceUpdate
from app.schemas.measurement import SensorReading, SensorUpload
from app.services import sensor_service


router = APIRouter(tags=["Devices"])
logger = logging.getLogger("app.routes.devices")


@router.get("/edge/devices", summary="List edge devices")
@router.get("/devices", summary="Alias: list devices")
def edge_devices(current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)):
    return sensor_service.list_devices(current_user.id, db=db, is_admin=current_user.is_admin())


@router.post("/edge/devices", summary="Register a sensor")
def edge_device_create(
    payload: DeviceCreate,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    """
    Returns the sensor and its ``key``. Only a fingerprint of the key is stored, so
    this is the only time it can be read.
    """
    device, key = sensor_service.create(current_user.id, payload, db=db, is_admin=current_user.is_admin())
    return {"device": device, "key": key}


@router.get("/edge/devices/{device_id}", summary="Get edge device detail")
def edge_device_detail(
    device_id: str, current_user: CurrentUser = Depends(get_current_user), db: Optional[Session] = Depends(get_db)
):
    device = sensor_service.get_device(current_user.id, device_id, db=db, is_admin=current_user.is_admin())
    if not device:
        raise NotFound("Device not found")
    return device


@router.patch("/edge/devices/{device_id}", summary="Rename a sensor or move it to another pond")
def edge_device_update(
    device_id: str,
    payload: DeviceUpdate,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    return sensor_service.update(current_user.id, device_id, payload, db=db, is_admin=current_user.is_admin())


@router.delete("/edge/devices/{device_id}", summary="Remove a sensor and its key, not its readings")
def edge_device_delete(
    device_id: str,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    sensor_service.delete(current_user.id, device_id, db=db, is_admin=current_user.is_admin())
    return {"ok": True}


@router.post("/edge/devices/{device_id}/key", summary="Create a new key; the previous one stops working")
def edge_device_new_key(
    device_id: str,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    device, key = sensor_service.change_key(current_user.id, device_id, db=db, is_admin=current_user.is_admin())
    return {"device": device, "key": key}


@router.delete("/edge/devices/{device_id}/key", summary="Revoke the key: the sensor can no longer send")
def edge_device_revoke_key(
    device_id: str,
    current_user: CurrentUser = Depends(require_write_access),
    db: Optional[Session] = Depends(get_db),
):
    device, _ = sensor_service.change_key(
        current_user.id, device_id, db=db, is_admin=current_user.is_admin(), revoke=True
    )
    return device


@router.get("/edge/devices/{device_id}/history", summary="Get edge device history")
def edge_device_history(
    device_id: str,
    limit: int = Query(default=200, ge=1, le=1000),
    current_user: CurrentUser = Depends(get_current_user),
    db: Optional[Session] = Depends(get_db),
):
    history = sensor_service.get_history(
        current_user.id, device_id, limit=limit, db=db, is_admin=current_user.is_admin()
    )
    if history is None:
        raise NotFound("Device not found")
    return history


# ── Lo que manda un sensor ───────────────────────────────────────────────────

def get_sensor(
    request: Request,
    x_device_key: str = Header(default="", description="Key of the sensor, from POST /edge/devices"),
    db: Optional[Session] = Depends(get_db),
) -> sensor_service.Sensor:
    ip = rate_limit.client_ip(request)
    rate_limit.bad_device_keys_by_client.check(ip)
    sensor = sensor_service.find_by_key(x_device_key.strip(), db) if x_device_key.strip() else None
    if sensor is None:
        rate_limit.bad_device_keys_by_client.hit(ip)
        raise HTTPException(status_code=401, detail="Invalid device key")
    rate_limit.uploads_by_device.spend(sensor.device_id)
    return sensor


def _problem(error: ValidationError) -> str:
    first = error.errors(include_url=False, include_context=False, include_input=False)[0]
    where = ".".join(str(part) for part in first["loc"])
    return "{0}: {1}".format(where, first["msg"]) if where else first["msg"]


@router.post("/edge/readings", summary="Send readings from a sensor")
def edge_readings(
    payload: SensorUpload,
    background: BackgroundTasks,
    sensor: sensor_service.Sensor = Depends(get_sensor),
    db: Optional[Session] = Depends(get_db),
):
    """
    Up to 500 readings, in any order. With ``measured_at`` they keep the time they were
    measured and can be sent again: the ones already saved are counted as ``repeated``.

    Leave out a parameter the sensor has no probe for; send ``null`` if the probe
    failed. A reading that is not valid goes in ``rejected`` and does not stop the others,
    so whoever sends them can take the whole batch off its queue.
    """
    readings: List[SensorReading] = []
    rejected: List[Dict[str, Any]] = []
    for index, item in enumerate(payload.readings):
        try:
            readings.append(SensorReading.model_validate(item))
        except ValidationError as exc:
            rejected.append({"index": index, "error": _problem(exc)})
    result = {"saved": 0, "repeated": 0, "pond_status": None}
    if readings:
        result = sensor_service.save_readings(sensor, readings, db=db, notify=background.add_task)
    logger.info(
        "sensor readings device_id=%s pond_id=%s saved=%s repeated=%s rejected=%s",
        sensor.device_id, sensor.pond_id, result["saved"], result["repeated"], len(rejected),
    )
    return {**result, "rejected": rejected}
