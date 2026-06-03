from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories import alerts_repository, devices_repository, measurements_repository, ponds_repository, settings_repository
from app.repositories.ponds_repository import pond_to_dict
from app.schemas.measurement import MeasurementCreate
from app.schemas.pond import PondCreate, PondUpdate
from app.schemas.settings import SettingsPayload
from app.services import demo_store
from app.services import pond_service as memory_ponds
from app.services.alert_service import list_alerts as memory_list_alerts
from app.services.alert_service import list_alerts_by_pond as memory_list_alerts_by_pond
from app.services.alert_service import resolve_alert as memory_resolve_alert
from app.services.anomaly_service import analyze_measurement


def use_database(db: Optional[Session]) -> bool:
    return settings.database_enabled and db is not None


def storage_name() -> str:
    return "database" if settings.database_enabled else "in-memory"


def list_ponds(user_id: str, db: Optional[Session] = None, role: str = "owner"):
    if use_database(db):
        if role == "admin":
            return ponds_repository.list_all_ponds(db)
        return ponds_repository.list_ponds_by_user(db, user_id)
    return memory_ponds.list_ponds(user_id)


def pond_exists(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False) -> bool:
    if use_database(db):
        return ponds_repository.get_pond_by_id(db, user_id, pond_id, is_admin=is_admin) is not None
    return pond_id in demo_store.get_user_store(user_id)["ponds"]


def get_pond(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        row = ponds_repository.get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
        return pond_to_dict(row) if row else None
    return memory_ponds.get_pond(user_id, pond_id)


def create_pond(user_id: str, payload: PondCreate, db: Optional[Session] = None):
    if use_database(db):
        return ponds_repository.create_pond(db, user_id, payload)
    return memory_ponds.create_pond(user_id, payload)


def update_pond(user_id: str, pond_id: str, payload: PondUpdate, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        return ponds_repository.update_pond(db, user_id, pond_id, payload, is_admin=is_admin)
    return memory_ponds.update_pond(user_id, pond_id, payload)


def delete_pond(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False) -> bool:
    if use_database(db):
        return ponds_repository.delete_pond(db, user_id, pond_id, is_admin=is_admin)
    return memory_ponds.delete_pond(user_id, pond_id)


def get_pond_history(user_id: str, pond_id: str, limit: Optional[int] = None, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        return measurements_repository.list_history(db, user_id, pond_id, limit=limit, is_admin=is_admin)
    return memory_ponds.get_pond_history(user_id, pond_id, limit=limit)


def get_pond_status(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        pond = ponds_repository.get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
        if not pond:
            return None
        latest = measurements_repository.latest_measurement(db, user_id, pond_id, is_admin=is_admin)
        if latest:
            return {**pond_to_dict(pond), **latest, "last_update": latest["timestamp"], "last_measurement": latest["timestamp"]}
        timestamp = pond.last_update.isoformat() if pond.last_update else datetime.utcnow().isoformat()
        return {
            **pond_to_dict(pond),
            "timestamp": timestamp,
            "created_at": timestamp,
            "temperature": None,
            "ph": None,
            "oxygen": None,
            "dissolved_oxygen": None,
            "turbidity": None,
            "nitrite": None,
            "ammonia": None,
            "score": 0,
            "anomaly_score": 0,
            "risk_score": 0,
            "threshold": 0.4,
            "is_anomaly": False,
            "severity": "normal",
            "status": pond.status,
            "system_state": pond.status,
            "model_version": settings.model_version,
            "recommendations": ["Continuar monitoreo regular."],
        }
    return memory_ponds.get_pond_status(user_id, pond_id)


def list_statuses(user_id: str, db: Optional[Session] = None):
    if use_database(db):
        return [get_pond_status(user_id, item["pond_id"], db=db) for item in list_ponds(user_id, db=db)]
    return memory_ponds.list_statuses(user_id)


def create_measurement(user_id: str, payload: MeasurementCreate, db: Optional[Session] = None):
    if not use_database(db):
        return memory_ponds.create_measurement(user_id, payload)

    oxygen = payload.oxygen if payload.oxygen is not None else payload.dissolved_oxygen
    if oxygen is None:
        raise ValueError("oxygen or dissolved_oxygen is required")

    data = {
        "pond_id": payload.pond_id,
        "temperature": payload.temperature,
        "ph": payload.ph,
        "oxygen": oxygen,
        "dissolved_oxygen": oxygen,
        "turbidity": payload.turbidity,
        "nitrite": payload.nitrite or 0.0,
        "ammonia": payload.ammonia or 0.0,
    }
    analysis = analyze_measurement(data)
    measurement = measurements_repository.create_measurement(db, user_id, payload.pond_id, payload, analysis)
    ponds_repository.update_pond_status(db, user_id, payload.pond_id, analysis["status"], datetime.utcnow())
    alert = alerts_repository.create_alert(db, user_id, payload.pond_id, analysis) if analysis["is_anomaly"] else None
    return {"measurement": measurement, "analysis": analysis, "alert": alert}


def list_alerts(user_id: str, limit: Optional[int] = None, db: Optional[Session] = None):
    if use_database(db):
        return alerts_repository.list_alerts_by_user(db, user_id, limit=limit)
    return memory_list_alerts(user_id, limit=limit)


def list_alerts_by_pond(user_id: str, pond_id: str, limit: Optional[int] = None, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        return alerts_repository.list_alerts_by_pond(db, user_id, pond_id, limit=limit, is_admin=is_admin)
    return memory_list_alerts_by_pond(user_id, pond_id, limit=limit)


def resolve_alert(user_id: str, alert_id: str, db: Optional[Session] = None):
    if use_database(db):
        return alerts_repository.resolve_alert(db, user_id, alert_id)
    return memory_resolve_alert(user_id, alert_id)


def list_devices(user_id: str, db: Optional[Session] = None):
    if use_database(db):
        return devices_repository.list_devices_by_user(db, user_id)
    return demo_store.get_user_store(user_id)["devices"]


def get_device(user_id: str, device_id: str, db: Optional[Session] = None):
    if use_database(db):
        return devices_repository.get_device_by_id(db, user_id, device_id)
    for device in demo_store.get_user_store(user_id)["devices"]:
        if device["device_id"] == device_id:
            return device
    return None


def get_device_history(user_id: str, device_id: str, limit: int = 200, db: Optional[Session] = None):
    if use_database(db):
        device = devices_repository.get_device_by_id(db, user_id, device_id)
        if not device:
            return None
        last_seen = datetime.fromisoformat(device["last_seen"]) if device.get("last_seen") else datetime.utcnow()
        return [
            {
                "ts": (last_seen - timedelta(hours=hour)).isoformat(),
                "battery_percent": max((device.get("battery") or 0) - hour, 0),
                "is_online": device.get("is_online", False),
                "ai_system_state": device.get("ai_system_state"),
                "ai_risk_level": device.get("ai_risk_level"),
                "ai_risk_value": device.get("ai_risk_value"),
                "ai_confidence": device.get("ai_confidence"),
            }
            for hour in range(limit)
        ]
    history = demo_store.get_user_store(user_id)["device_history"]
    if device_id not in history:
        return None
    return history[device_id][:limit]


def get_settings(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        return settings_repository.ensure_settings(db, user_id, pond_id, is_admin=is_admin)
    store = demo_store.get_user_store(user_id)
    if pond_id not in store["settings"]:
        store["settings"][pond_id] = demo_store.default_settings(pond_id)
    return store["settings"][pond_id]


def update_settings(user_id: str, pond_id: str, payload: SettingsPayload, db: Optional[Session] = None, is_admin: bool = False):
    if use_database(db):
        return settings_repository.update_settings(db, user_id, pond_id, payload, is_admin=is_admin)
    store = demo_store.get_user_store(user_id)
    current = dict(store["settings"].get(pond_id, demo_store.default_settings(pond_id)))
    data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
    thresholds = data.pop("thresholds", None)
    if thresholds:
        current["ph_min"] = thresholds.get("phMin", current["ph_min"])
        current["ph_max"] = thresholds.get("phMax", current["ph_max"])
        current["temperature_min"] = thresholds.get("tempMin", current["temperature_min"])
        current["temperature_max"] = thresholds.get("tempMax", current["temperature_max"])
        current["turbidity_max"] = thresholds.get("turbidityMax", current["turbidity_max"])
        current["oxygen_min"] = thresholds.get("oxygenMin", current["oxygen_min"])
    for key, value in data.items():
        if value is not None:
            current[key] = value
    current["updated_at"] = demo_store.utc_now()
    store["settings"][pond_id] = demo_store.settings_response(pond_id, current)
    return store["settings"][pond_id]
