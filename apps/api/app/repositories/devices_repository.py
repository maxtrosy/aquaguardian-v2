from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.device import Device


def device_to_dict(row: Device) -> Dict[str, Any]:
    last_seen = row.last_seen.isoformat() if row.last_seen else None
    is_online = row.status == "online"
    return {
        "id": row.device_id,
        "device_id": row.device_id,
        "pond_id": row.pond_id,
        "name": row.name,
        "status": row.status,
        "battery": row.battery,
        "battery_percent": row.battery,
        "is_online": is_online,
        "device_kind": "water-quality-sensor",
        "hardware": "AquaGuardian Edge v2",
        "firmware": "mvp-1.0.0",
        "location": None,
        "notes": "Database device",
        "last_seen": last_seen,
        "last_seen_at": last_seen,
        "last_sync_at": last_seen,
        "ai_system_state": None,
        "ai_risk_level": None,
        "ai_risk_value": None,
        "ai_confidence": None,
    }


def list_devices_by_user(db: Session, user_id: str) -> List[Dict[str, Any]]:
    rows = db.query(Device).filter(Device.user_id == user_id).order_by(Device.device_id.asc()).all()
    return [device_to_dict(row) for row in rows]


def get_device_by_id(db: Session, user_id: str, device_id: str) -> Optional[Dict[str, Any]]:
    row = db.query(Device).filter(Device.user_id == user_id, Device.device_id == device_id).first()
    return device_to_dict(row) if row else None


def create_device(db: Session, user_id: str, pond_id: str, device_id: str, name: str, status: str, battery: int) -> Dict[str, Any]:
    row = Device(
        device_id=device_id,
        user_id=user_id,
        pond_id=pond_id,
        name=name,
        status=status,
        battery=battery,
        last_seen=datetime.utcnow(),
        created_at=datetime.utcnow(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return device_to_dict(row)
