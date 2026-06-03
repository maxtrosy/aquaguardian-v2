from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.settings import PondSettings


def settings_to_dict(row: PondSettings) -> Dict[str, Any]:
    updated_at = row.updated_at.isoformat() if row.updated_at else None
    data = {
        "pond_id": row.pond_id,
        "updated_at": updated_at,
        "ph_min": row.ph_min,
        "ph_max": row.ph_max,
        "temperature_min": row.temperature_min,
        "temperature_max": row.temperature_max,
        "oxygen_min": row.oxygen_min,
        "turbidity_max": row.turbidity_max,
        "ammonia_max": row.ammonia_max,
        "nitrite_max": row.nitrite_max,
    }
    data["thresholds"] = {
        "phMin": row.ph_min,
        "phMax": row.ph_max,
        "tempMin": row.temperature_min,
        "tempMax": row.temperature_max,
        "turbidityMax": row.turbidity_max,
        "oxygenMin": row.oxygen_min,
    }
    data["aiConfig"] = {"inferenceFrequency": 15}
    data["notifications"] = {"autoAlerts": True, "emailNotifications": False}
    return data


def get_settings(db: Session, user_id: str, pond_id: str, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    if is_admin:
        row = db.query(PondSettings).filter(PondSettings.pond_id == pond_id).first()
    else:
        row = db.query(PondSettings).filter(PondSettings.user_id == user_id, PondSettings.pond_id == pond_id).first()
    return settings_to_dict(row) if row else None


def ensure_settings(db: Session, user_id: str, pond_id: str, is_admin: bool = False) -> Dict[str, Any]:
    existing = get_settings(db, user_id, pond_id, is_admin=is_admin)
    if existing:
        return existing
    now = datetime.utcnow()
    row = PondSettings(user_id=user_id, pond_id=pond_id, created_at=now, updated_at=now)
    db.add(row)
    db.commit()
    db.refresh(row)
    return settings_to_dict(row)


def update_settings(db: Session, user_id: str, pond_id: str, payload: Any, is_admin: bool = False) -> Dict[str, Any]:
    if is_admin:
        row = db.query(PondSettings).filter(PondSettings.pond_id == pond_id).first()
    else:
        row = db.query(PondSettings).filter(PondSettings.user_id == user_id, PondSettings.pond_id == pond_id).first()
    if not row:
        now = datetime.utcnow()
        row = PondSettings(user_id=user_id, pond_id=pond_id, created_at=now, updated_at=now)
        db.add(row)
        db.flush()

    data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
    thresholds = data.pop("thresholds", None)
    if thresholds:
        data["ph_min"] = thresholds.get("phMin", row.ph_min)
        data["ph_max"] = thresholds.get("phMax", row.ph_max)
        data["temperature_min"] = thresholds.get("tempMin", row.temperature_min)
        data["temperature_max"] = thresholds.get("tempMax", row.temperature_max)
        data["turbidity_max"] = thresholds.get("turbidityMax", row.turbidity_max)
        data["oxygen_min"] = thresholds.get("oxygenMin", row.oxygen_min)
    for field, value in data.items():
        if value is not None and hasattr(row, field):
            setattr(row, field, value)
    row.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(row)
    return settings_to_dict(row)
