from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.schemas.measurement import MeasurementCreate
from app.schemas.pond import PondCreate, PondUpdate
from app.services import demo_store
from app.services.alert_service import create_alert
from app.services.anomaly_service import analyze_measurement


def _store(user_id: str) -> Dict[str, Any]:
    return demo_store.get_user_store(user_id)


def _assigned_pond_ids(user_id: str) -> List[str]:
    user = demo_store.get_user_by_id(user_id)
    assignments = user.get("pond_assignments", []) if user else []
    result = []
    for item in assignments:
        pond_id = item.get("pond_id") if isinstance(item, dict) else item
        if pond_id:
            result.append(pond_id)
    return result


def _find_pond(pond_id: str) -> Optional[Dict[str, Any]]:
    for data in demo_store.USER_DATA.values():
        pond = data.get("ponds", {}).get(pond_id)
        if pond:
            return pond
    return None


def get_pond(user_id: str, pond_id: str) -> Optional[Dict[str, Any]]:
    pond = _store(user_id)["ponds"].get(pond_id)
    if pond:
        return pond
    if pond_id in _assigned_pond_ids(user_id):
        return _find_pond(pond_id)
    return None


def list_ponds(user_id: str) -> List[Dict[str, Any]]:
    ponds = {pond["pond_id"]: pond for pond in _store(user_id)["ponds"].values()}
    for pond_id in _assigned_pond_ids(user_id):
        pond = _find_pond(pond_id)
        if pond:
            ponds[pond_id] = pond
    return list(ponds.values())


def create_pond(user_id: str, payload: PondCreate) -> Dict[str, Any]:
    store = _store(user_id)
    name = payload.name or payload.pond_id
    location = payload.location or "Demo Farm"
    status = payload.status or "active"
    pond = {
        "id": payload.pond_id,
        "pond_id": payload.pond_id,
        "name": name,
        "location": location,
        "status": "normal" if status in ("active", "normal") else status,
        "system_state": "normal",
        "operational_status": status if status in ("active", "inactive") else "active",
        "last_update": demo_store.utc_now(),
        "last_measurement": None,
    }
    store["ponds"][payload.pond_id] = pond
    store["measurements"][payload.pond_id] = []
    store["settings"][payload.pond_id] = demo_store.default_settings(payload.pond_id)
    return pond


def update_pond(user_id: str, pond_id: str, payload: PondUpdate) -> Optional[Dict[str, Any]]:
    pond = _store(user_id)["ponds"].get(pond_id)
    if not pond:
        return None
    data = payload.dict(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        pond["name"] = data["name"]
    if "location" in data and data["location"] is not None:
        pond["location"] = data["location"]
    if "status" in data and data["status"] is not None:
        status = data["status"]
        if status in ("active", "inactive"):
            pond["operational_status"] = status
        else:
            pond["status"] = status
            pond["system_state"] = status
    return pond


def delete_pond(user_id: str, pond_id: str) -> bool:
    store = _store(user_id)
    if pond_id not in store["ponds"]:
        return False
    store["ponds"].pop(pond_id, None)
    store["measurements"].pop(pond_id, None)
    store["settings"].pop(pond_id, None)
    store["alerts"][:] = [alert for alert in store["alerts"] if alert["pond_id"] != pond_id]
    store["devices"][:] = [device for device in store["devices"] if device["pond_id"] != pond_id]
    return True


def get_pond_history(user_id: str, pond_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    store = _store(user_id)
    if pond_id not in store["measurements"] and pond_id in _assigned_pond_ids(user_id):
        for data in demo_store.USER_DATA.values():
            if pond_id in data.get("measurements", {}):
                store = data
                break
    history = store["measurements"].get(pond_id, [])
    return history[-limit:] if limit else history


def get_pond_status(user_id: str, pond_id: str) -> Optional[Dict[str, Any]]:
    store = _store(user_id)
    pond = store["ponds"].get(pond_id)
    if not pond and pond_id in _assigned_pond_ids(user_id):
        for data in demo_store.USER_DATA.values():
            if pond_id in data.get("ponds", {}):
                store = data
                pond = data["ponds"][pond_id]
                break
    if not pond:
        return None
    history = store["measurements"].get(pond_id, [])
    if not history:
        return {
            **pond,
            "timestamp": pond["last_update"],
            "created_at": pond["last_update"],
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
            "status": pond["status"],
            "system_state": pond["system_state"],
            "model_version": settings.model_version,
            "recommendations": ["Continuar monitoreo regular."],
        }
    latest = history[-1]
    return {
        **pond,
        **latest,
        "last_update": latest["timestamp"],
        "last_measurement": latest["timestamp"],
    }


def list_statuses(user_id: str) -> List[Dict[str, Any]]:
    return [status for status in (get_pond_status(user_id, pond["pond_id"]) for pond in list_ponds(user_id)) if status]


def create_measurement(user_id: str, payload: MeasurementCreate) -> Dict[str, Any]:
    store = _store(user_id)
    oxygen = payload.oxygen if payload.oxygen is not None else payload.dissolved_oxygen
    if oxygen is None:
        raise ValueError("oxygen or dissolved_oxygen is required")

    timestamp = datetime.utcnow().isoformat()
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
    thresholds = demo_store.effective_thresholds(user_id, payload.pond_id)
    analysis = analyze_measurement(data, thresholds)
    count = len(store["measurements"].get(payload.pond_id, [])) + 1
    measurement = {
        "id": "{0}-{1}".format(payload.pond_id, count),
        "pond_id": payload.pond_id,
        "timestamp": timestamp,
        "created_at": timestamp,
        **data,
        "score": analysis["score"],
        "anomaly_score": analysis["anomaly_score"],
        "risk_score": analysis["score"],
        "risk_value": analysis["score"],
        "risk_confidence": 0.92,
        "threshold": analysis["threshold"],
        "is_anomaly": analysis["is_anomaly"],
        "severity": analysis["severity"],
        "status": analysis["status"],
        "system_state": analysis["status"],
        "risk_level": analysis["severity"],
        "alert_level": analysis["severity"],
        "alert_reason": ", ".join(analysis["messages"]),
        "recommendations": analysis["recommendations"],
        "recommendation_priority": "high" if analysis["severity"] == "high" else analysis["severity"],
        "model_version": analysis["model_version"],
    }
    store["measurements"].setdefault(payload.pond_id, []).append(measurement)

    pond = store["ponds"][payload.pond_id]
    pond["status"] = analysis["status"]
    pond["system_state"] = analysis["status"]
    pond["last_update"] = timestamp
    pond["last_measurement"] = timestamp

    alert = create_alert(user_id, payload.pond_id, analysis) if analysis["is_anomaly"] else None
    return {"measurement": measurement, "analysis": analysis, "alert": alert}
