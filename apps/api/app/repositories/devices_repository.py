from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core import clock
from app.core.config import settings
from app.models.device import Device
from app.repositories.ponds_repository import accessible_pond_ids


def device_to_dict(row: Device) -> Dict[str, Any]:
    last_seen = clock.iso(row.last_seen)
    # "online" guardado solo dice como estaba en su ultima lectura: manda cuando fue.
    silent = row.last_seen is None or (
        clock.utc_now() - row.last_seen > timedelta(minutes=settings.device_offline_after_minutes)
    )
    status = "offline" if row.status == "online" and silent else row.status
    return {
        "id": row.device_id,
        "device_id": row.device_id,
        "pond_id": row.pond_id,
        "name": row.name,
        "status": status,
        "battery": row.battery,
        "battery_percent": row.battery,
        "voltage": row.voltage,
        "signal_dbm": row.signal_dbm,
        "has_key": row.key_hash is not None,
        "key_hint": row.key_hint,
        "key_created_at": clock.iso(row.key_created_at),
        "is_online": status == "online",
        "device_kind": "water-quality-sensor",
        "hardware": None,
        "firmware": None,
        "location": None,
        "notes": None,
        "last_seen": last_seen,
        "last_seen_at": last_seen,
        "last_sync_at": last_seen,
        "ai_system_state": None,
        "ai_risk_level": None,
        "ai_risk_value": None,
        "ai_confidence": None,
    }


def _visible(db: Session, user_id: str, is_admin: bool):
    return db.query(Device).filter(Device.pond_id.in_(accessible_pond_ids(user_id, is_admin)))


def list_devices(db: Session, user_id: str, is_admin: bool = False) -> List[Dict[str, Any]]:
    return [device_to_dict(row) for row in _visible(db, user_id, is_admin).order_by(Device.device_id.asc())]


def find_device(db: Session, user_id: str, device_id: str, is_admin: bool = False) -> Optional[Device]:
    return _visible(db, user_id, is_admin).filter(Device.device_id == device_id).first()


def get_device(db: Session, user_id: str, device_id: str, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    row = find_device(db, user_id, device_id, is_admin)
    return device_to_dict(row) if row else None


def get_by_key_hash(db: Session, key_hash: str) -> Optional[Device]:
    return db.query(Device).filter(Device.key_hash == key_hash).first()


def create_device(db: Session, owner_id: str, device_id: str, pond_id: str, name: str) -> Device:
    """Nace sin conexion: pasa a "en linea" con su primera lectura."""
    row = Device(
        device_id=device_id, user_id=owner_id, pond_id=pond_id, name=name,
        status="offline", created_at=clock.utc_now(),
    )
    db.add(row)
    db.flush()
    return row


def device_id_taken(db: Session, device_id: str) -> bool:
    return db.query(Device.id).filter(Device.device_id == device_id).first() is not None


def set_key(db: Session, row: Device, key_hash: Optional[str], hint: Optional[str]) -> None:
    """Sin clave, el sensor deja de poder enviar."""
    row.key_hash, row.key_hint = key_hash, hint
    row.key_created_at = clock.utc_now() if key_hash else None
    db.flush()


def get_in_pond(db: Session, pond_id: str, device_id: str) -> Optional[Device]:
    return db.query(Device).filter(Device.pond_id == pond_id, Device.device_id == device_id).first()


def record_signal(
    row: Device, moment: datetime, battery: Optional[int], voltage: Optional[float], signal_dbm: Optional[int]
) -> None:
    row.last_seen, row.status = moment, "online"
    if battery is not None:
        row.battery = battery
    if voltage is not None:
        row.voltage = voltage
    if signal_dbm is not None:
        row.signal_dbm = signal_dbm
