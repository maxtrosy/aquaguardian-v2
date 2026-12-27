from datetime import datetime
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.core import clock
from app.models.settings import PondSettings


SETTINGS_KEYS = (
    "ph_min", "ph_max", "temperature_min", "temperature_max", "oxygen_min",
    "turbidity_max", "ammonia_max", "nitrite_max",
    "inference_frequency", "auto_alerts", "email_notifications",
)


def _row(db: Session, owner_id: str, pond_id: str) -> Optional[PondSettings]:
    return (
        db.query(PondSettings)
        .filter(PondSettings.user_id == owner_id, PondSettings.pond_id == pond_id)
        .order_by(PondSettings.id.desc())
        .first()
    )


def load(db: Session, owner_id: str, pond_id: str) -> Optional[Tuple[Dict[str, Any], datetime]]:
    row = _row(db, owner_id, pond_id)
    return ({key: getattr(row, key) for key in SETTINGS_KEYS}, row.updated_at) if row else None


def save(db: Session, owner_id: str, pond_id: str, values: Dict[str, Any]) -> None:
    now = clock.utc_now()
    row = _row(db, owner_id, pond_id)
    if row is None:
        row = PondSettings(user_id=owner_id, pond_id=pond_id, created_at=now)
        db.add(row)
    for key in SETTINGS_KEYS:
        setattr(row, key, values[key])
    row.updated_at = now
    db.flush()


def remove(db: Session, owner_id: str, pond_id: str) -> None:
    db.query(PondSettings).filter(PondSettings.user_id == owner_id, PondSettings.pond_id == pond_id).delete(
        synchronize_session=False
    )
