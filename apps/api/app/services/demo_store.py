from datetime import datetime, timedelta
from random import uniform
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.services.anomaly_service import analyze_measurement


DEFAULT_USER_ID = "dev-admin"

USERS: Dict[str, Dict[str, Any]] = {
    "admin@aquaguardian.com": {
        "id": "dev-admin",
        "name": "AquaGuardian Admin",
        "email": "admin@aquaguardian.com",
        "password": "aquaguardian123",
        "role": "admin",
    },
    "finca@aquaguardian.com": {
        "id": "user-finca",
        "name": "Finca Demo",
        "email": "finca@aquaguardian.com",
        "password": "finca12345",
        "role": "owner",
    },
    "tecnico@aquaguardian.com": {
        "id": "user-tecnico",
        "name": "Técnico Demo",
        "email": "tecnico@aquaguardian.com",
        "password": "tecnico123",
        "role": "technician",
    },
}

TOKEN_TO_USER_ID = {
    "dev-token-dev-admin": "dev-admin",
    "dev-token-user-finca": "user-finca",
    "dev-token-user-tecnico": "user-tecnico",
}

USER_DATA: Dict[str, Dict[str, Any]] = {}

DEFAULT_SETTINGS = {
    "ph_min": 6.5,
    "ph_max": 8.5,
    "temperature_min": 20.0,
    "temperature_max": 32.0,
    "oxygen_min": 4.0,
    "turbidity_max": 50.0,
    "ammonia_max": 0.5,
    "nitrite_max": 0.5,
}


def utc_now() -> str:
    return datetime.utcnow().isoformat()


def public_user(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
    }


def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    for user in USERS.values():
        if user["id"] == user_id:
            return user
    return None


def get_user_id_from_token(token: str) -> Optional[str]:
    token = token.strip()
    if token.lower().startswith("bearer "):
        token = token.split(" ", 1)[1].strip()
    return TOKEN_TO_USER_ID.get(token)


def get_user_store(user_id: str) -> Dict[str, Any]:
    return USER_DATA.setdefault(
        user_id,
        {
            "ponds": {},
            "measurements": {},
            "alerts": [],
            "devices": [],
            "device_history": {},
            "settings": {},
            # Phase 13 hybrid settings: global defaults + explicit per-pond overrides.
            "global_settings": None,
            "pond_overrides": {},
        },
    )


# ── Phase 13: hybrid settings (global + per-pond overrides) ──────────────────

GLOBAL_POND_ID = "__global__"

THRESHOLD_KEYS = [
    "ph_min", "ph_max", "temperature_min", "temperature_max",
    "oxygen_min", "turbidity_max", "ammonia_max", "nitrite_max",
]


def _merge_settings(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Field-level merge: override values win when present (not None)."""
    merged = dict(base)
    for key in THRESHOLD_KEYS:
        if override.get(key) is not None:
            merged[key] = override[key]
    for key in ("aiConfig", "notifications"):
        if override.get(key) is not None:
            merged[key] = override[key]
    return merged


def get_global_settings(user_id: str) -> Dict[str, Any]:
    store = get_user_store(user_id)
    if store.get("global_settings") is None:
        values = dict(DEFAULT_SETTINGS)
        values["updated_at"] = utc_now()
        store["global_settings"] = settings_response(GLOBAL_POND_ID, values)
    return store["global_settings"]


def set_global_settings(user_id: str, values: Dict[str, Any]) -> Dict[str, Any]:
    store = get_user_store(user_id)
    current = dict(get_global_settings(user_id))
    merged = _merge_settings(current, values)
    merged["updated_at"] = utc_now()
    store["global_settings"] = settings_response(GLOBAL_POND_ID, merged)
    return store["global_settings"]


def get_pond_override(user_id: str, pond_id: str) -> Optional[Dict[str, Any]]:
    return get_user_store(user_id)["pond_overrides"].get(pond_id)


def set_pond_override(user_id: str, pond_id: str, values: Dict[str, Any]) -> Dict[str, Any]:
    store = get_user_store(user_id)
    # Start from the current effective settings so partial updates keep other fields.
    base = effective_settings(user_id, pond_id)
    merged = _merge_settings(base, values)
    merged["updated_at"] = utc_now()
    store["pond_overrides"][pond_id] = settings_response(pond_id, merged)
    return store["pond_overrides"][pond_id]


def effective_settings(user_id: str, pond_id: str) -> Dict[str, Any]:
    """Resolve effective settings: pond override → global → hardcoded defaults."""
    override = get_pond_override(user_id, pond_id)
    if override is not None:
        return settings_response(pond_id, dict(override))
    global_settings = get_global_settings(user_id)
    return settings_response(pond_id, dict(global_settings))


def effective_thresholds(user_id: str, pond_id: str) -> Dict[str, Any]:
    """Flat dict of the 8 numeric thresholds the rules engine consumes."""
    eff = effective_settings(user_id, pond_id)
    return {key: eff.get(key) for key in THRESHOLD_KEYS}


def settings_response(pond_id: str, values: Dict[str, Any]) -> Dict[str, Any]:
    response = dict(values)
    response.update(
        {
            "pond_id": pond_id,
            "updated_at": values.get("updated_at", utc_now()),
            "thresholds": {
                "phMin": values["ph_min"],
                "phMax": values["ph_max"],
                "tempMin": values["temperature_min"],
                "tempMax": values["temperature_max"],
                "turbidityMax": values["turbidity_max"],
                "oxygenMin": values["oxygen_min"],
            },
            "aiConfig": values.get("aiConfig", {"inferenceFrequency": 15}),
            "notifications": values.get(
                "notifications",
                {"autoAlerts": True, "emailNotifications": False},
            ),
        }
    )
    return response


def default_settings(pond_id: str) -> Dict[str, Any]:
    values = dict(DEFAULT_SETTINGS)
    values["pond_id"] = pond_id
    values["updated_at"] = utc_now()
    return settings_response(pond_id, values)


def _demo_values(pond_id: str, index: int) -> Dict[str, float]:
    if ("003" in pond_id or "006" in pond_id) and index >= 19:
        return {
            "ph": round(uniform(5.4, 6.2), 2),
            "oxygen": round(uniform(2.4, 3.8), 2),
            "turbidity": round(uniform(55, 90), 2),
            "temperature": round(uniform(30, 34), 2),
            "ammonia": round(uniform(0.55, 0.9), 3),
            "nitrite": round(uniform(0.35, 0.7), 3),
        }
    if ("002" in pond_id or "004" in pond_id or "005" in pond_id) and index >= 16:
        return {
            "ph": round(uniform(6.2, 6.7), 2),
            "oxygen": round(uniform(3.7, 4.5), 2),
            "turbidity": round(uniform(35, 58), 2),
            "temperature": round(uniform(28, 32), 2),
            "ammonia": round(uniform(0.2, 0.5), 3),
            "nitrite": round(uniform(0.1, 0.4), 3),
        }
    return {
        "ph": round(uniform(6.8, 7.8), 2),
        "oxygen": round(uniform(5.5, 7.5), 2),
        "turbidity": round(uniform(8, 28), 2),
        "temperature": round(uniform(24, 30), 2),
        "ammonia": round(uniform(0.0, 0.25), 3),
        "nitrite": round(uniform(0.0, 0.2), 3),
    }


def enrich_measurement(measurement: Dict[str, Any], analysis: Dict[str, Any]) -> Dict[str, Any]:
    alert_reason = ", ".join(analysis["messages"])
    return {
        **measurement,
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
        "alert_reason": alert_reason,
        "recommendations": analysis["recommendations"],
        "recommendation_priority": "high" if analysis["severity"] == "high" else analysis["severity"],
        "model_version": settings.model_version,
    }


def _seed_ponds(store: Dict[str, Any], ponds: List[tuple]) -> None:
    now = utc_now()
    for pond_id, name, location, status in ponds:
        store["ponds"][pond_id] = {
            "id": pond_id,
            "pond_id": pond_id,
            "name": name,
            "location": location,
            "status": status,
            "system_state": status,
            "operational_status": "active",
            "last_update": now,
            "last_measurement": now,
        }
        store["settings"][pond_id] = default_settings(pond_id)


def _seed_measurements(store: Dict[str, Any]) -> None:
    now = datetime.utcnow()
    for pond_id in store["ponds"]:
        store["measurements"][pond_id] = []
        for index in range(24):
            timestamp = (now - timedelta(hours=23 - index)).isoformat()
            values = _demo_values(pond_id, index)
            oxygen = values["oxygen"]
            base = {
                "id": "{0}-{1}".format(pond_id, index + 1),
                "pond_id": pond_id,
                "timestamp": timestamp,
                "created_at": timestamp,
                "temperature": values["temperature"],
                "ph": values["ph"],
                "oxygen": oxygen,
                "dissolved_oxygen": oxygen,
                "turbidity": values["turbidity"],
                "nitrite": values["nitrite"],
                "ammonia": values["ammonia"],
            }
            analysis = analyze_measurement(base)
            store["measurements"][pond_id].append(enrich_measurement(base, analysis))
        latest = store["measurements"][pond_id][-1]
        store["ponds"][pond_id]["status"] = latest["status"]
        store["ponds"][pond_id]["system_state"] = latest["status"]
        store["ponds"][pond_id]["last_update"] = latest["timestamp"]
        store["ponds"][pond_id]["last_measurement"] = latest["timestamp"]


def _seed_alerts(store: Dict[str, Any], alert_specs: List[tuple]) -> None:
    for pond_id, title, message, severity, hours_ago in alert_specs:
        timestamp = (datetime.utcnow() - timedelta(hours=hours_ago)).isoformat()
        score = 0.65 if severity == "medium" else 0.95
        store["alerts"].append(
            {
                "id": "alert-{0:03d}".format(len(store["alerts"]) + 1),
                "pond_id": pond_id,
                "title": title,
                "message": message,
                "severity": severity,
                "status": "active",
                "resolved": False,
                "created_at": timestamp,
                "timestamp": timestamp,
                "recommendations": [
                    "Revisar aireadores.",
                    "Tomar nueva medicion en 30 minutos.",
                ],
                "anomaly_score": score,
                "score": score,
            }
        )


def _seed_devices(store: Dict[str, Any], specs: List[tuple]) -> None:
    now = datetime.utcnow()
    for device_id, pond_id, name, status, battery, offset_hours in specs:
        last_seen = now - timedelta(hours=offset_hours)
        is_online = status == "online"
        latest = store["measurements"][pond_id][-1]
        device = {
            "id": device_id,
            "device_id": device_id,
            "pond_id": pond_id,
            "name": name,
            "status": status,
            "battery": battery,
            "battery_percent": battery,
            "is_online": is_online,
            "device_kind": "water-quality-sensor",
            "hardware": "AquaGuardian Edge v2",
            "firmware": "mvp-1.0.0",
            "location": store["ponds"][pond_id]["location"],
            "notes": "Demo edge device",
            "last_seen": last_seen.isoformat(),
            "last_seen_at": last_seen.isoformat(),
            "last_sync_at": last_seen.isoformat(),
            "ai_system_state": store["ponds"][pond_id]["status"],
            "ai_risk_level": store["ponds"][pond_id]["status"],
            "ai_risk_value": latest["anomaly_score"],
            "ai_confidence": 0.92,
        }
        store["devices"].append(device)
        store["device_history"][device_id] = [
            {
                "ts": (last_seen - timedelta(hours=hour)).isoformat(),
                "battery_percent": max(battery - hour, 0),
                "is_online": is_online,
                "ai_system_state": store["ponds"][pond_id]["status"],
                "ai_risk_level": store["ponds"][pond_id]["status"],
                "ai_risk_value": latest["anomaly_score"],
                "ai_confidence": 0.92,
            }
            for hour in range(24)
        ]


def seed_demo_data() -> None:
    if USER_DATA:
        return

    admin_store = get_user_store("dev-admin")
    _seed_ponds(
        admin_store,
        [
            ("pond-001", "Estanque Principal", "Zona Norte", "normal"),
            ("pond-002", "Estanque Juveniles", "Zona Sur", "warning"),
            ("pond-003", "Estanque Experimental", "Laboratorio", "critical"),
        ],
    )
    _seed_measurements(admin_store)
    _seed_alerts(
        admin_store,
        [
            ("pond-002", "Oxigeno bajo", "El oxigeno disuelto esta cerca del limite minimo recomendado.", "medium", 2),
            ("pond-003", "Condicion critica detectada", "Se detectaron valores anormales de pH, turbidez y oxigeno.", "high", 1),
        ],
    )
    _seed_devices(
        admin_store,
        [
            ("edge-001", "pond-001", "Sensor Principal", "online", 87, 0),
            ("edge-002", "pond-002", "Sensor Juveniles", "online", 74, 0),
            ("edge-003", "pond-003", "Sensor Experimental", "offline", 12, 3),
        ],
    )

    finca_store = get_user_store("user-finca")
    _seed_ponds(
        finca_store,
        [
            ("pond-004", "Estanque Tilapia Norte", "Finca Demo Norte", "normal"),
            ("pond-005", "Estanque Camarón Sur", "Finca Demo Sur", "warning"),
        ],
    )
    _seed_measurements(finca_store)
    _seed_alerts(
        finca_store,
        [
            ("pond-005", "Turbidez alta", "La turbidez esta por encima del rango esperado.", "medium", 3),
        ],
    )
    _seed_devices(
        finca_store,
        [
            ("finca-edge-001", "pond-004", "Sensor Finca Norte", "online", 92, 0),
            ("finca-edge-002", "pond-005", "Sensor Finca Sur", "online", 69, 1),
        ],
    )

    tecnico_store = get_user_store("user-tecnico")
    _seed_ponds(
        tecnico_store,
        [
            ("pond-006", "Estanque Auditoria", "Visita Tecnica", "critical"),
        ],
    )
    _seed_measurements(tecnico_store)
    _seed_alerts(
        tecnico_store,
        [
            ("pond-006", "Revision urgente", "Lecturas criticas detectadas durante la visita tecnica.", "high", 1),
        ],
    )
    _seed_devices(
        tecnico_store,
        [
            ("tech-edge-001", "pond-006", "Sensor Tecnico Portatil", "online", 56, 0),
        ],
    )


def store_summary() -> Dict[str, Any]:
    return {
        user_id: {
            "ponds": len(data["ponds"]),
            "measurements": sum(len(rows) for rows in data["measurements"].values()),
            "alerts": len(data["alerts"]),
            "devices": len(data["devices"]),
            "settings": len(data["settings"]),
        }
        for user_id, data in USER_DATA.items()
    }
