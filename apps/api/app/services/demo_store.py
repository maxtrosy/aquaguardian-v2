"""Datos de demostracion en memoria, para correr la API sin base de datos."""

from datetime import datetime, timedelta
from math import pi, sin
from random import Random
from typing import Any, Dict, List, Optional

from app.core import clock
from app.core.config import settings
from app.services.anomaly_service import analyze_measurement
from app.services.forecast_service import LOCAL_UTC_OFFSET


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


def get_user_store(user_id: str) -> Dict[str, Any]:
    return USER_DATA.setdefault(
        user_id,
        {
            "ponds": {},
            "measurements": {},
            "alerts": [],
            "devices": [],
            "device_history": {},
            "device_keys": {},  # huella de la clave -> device_id
            "settings": {},  # pond_id (o "__global__") -> (valores, fecha)
        },
    )


def owner_of(pond_id: str) -> Optional[str]:
    for user_id, data in USER_DATA.items():
        if pond_id in data["ponds"]:
            return user_id
    return None


def find_device(device_id: str) -> Optional[Dict[str, Any]]:
    return next((d for data in USER_DATA.values() for d in data["devices"] if d["device_id"] == device_id), None)


def set_device_key(device_id: str, key_hash: Optional[str]) -> None:
    """La huella va aparte del sensor para que nunca salga en una respuesta."""
    for data in USER_DATA.values():
        for old in [k for k, owner in data["device_keys"].items() if owner == device_id]:
            del data["device_keys"][old]
    if key_hash:
        get_user_store(owner_of(find_device(device_id)["pond_id"]))["device_keys"][key_hash] = device_id


def device_with_key(key_hash: str) -> Optional[Dict[str, Any]]:
    device_id = next((data["device_keys"][key_hash] for data in USER_DATA.values() if key_hash in data["device_keys"]), None)
    return find_device(device_id) if device_id else None


def new_device(device_id: str, pond_id: str, name: str) -> Dict[str, Any]:
    """Un sensor recien registrado: todavia no ha dicho nada."""
    unknown = dict.fromkeys((
        "battery", "battery_percent", "voltage", "signal_dbm", "hardware", "firmware", "location", "notes",
        "last_seen", "last_seen_at", "last_sync_at",
        "ai_system_state", "ai_risk_level", "ai_risk_value", "ai_confidence", "key_hint", "key_created_at",
    ))
    return {
        "id": device_id, "device_id": device_id, "pond_id": pond_id, "name": name,
        "status": "offline", "is_online": False, "device_kind": "water-quality-sensor", "has_key": False, **unknown,
    }


def measurement_view(
    measurement_id: str, timestamp: str, data: Dict[str, Any], analysis: Dict[str, Any], device_id: Optional[str] = None
) -> Dict[str, Any]:
    """Una lectura con su analisis, con la misma forma que devuelve la base de datos."""
    return {
        "id": measurement_id,
        "device_id": device_id,
        "timestamp": timestamp,
        "created_at": timestamp,
        **data,
        "score": analysis["score"],
        "anomaly_score": analysis["anomaly_score"],
        "risk_score": analysis["score"],
        "risk_value": analysis["score"],
        "risk_confidence": None,
        "threshold": analysis["threshold"],
        "is_anomaly": analysis["is_anomaly"],
        "severity": analysis["severity"],
        "status": analysis["status"],
        "system_state": analysis["status"],
        "risk_level": analysis["severity"],
        "alert_level": analysis["severity"],
        "alert_reason": ", ".join(analysis["messages"]),
        "recommendations": analysis["recommendations"],
        "recommendation_priority": analysis["severity"],
        "model_version": analysis["model_version"],
        "engine": analysis["engine"],
    }


# ── Datos de ejemplo ─────────────────────────────────────────────────────────

# Valores normales: el centro, lo que el dia y la noche los mueven, y el ruido del sensor.
NORMAL_WATER = {
    "ph": (7.35, 0.2, 0.03), "oxygen": (6.6, 0.9, 0.12), "turbidity": (18, 0, 1.2),
    "temperature": (27.2, 1.3, 0.1), "ammonia": (0.1, 0, 0.012), "nitrite": (0.08, 0, 0.01),
}
# Lo que cambia en las ultimas horas de los estanques con problemas.
LOW_OXYGEN = {"oxygen": (3.2, 3.8), "temperature": (29, 31.5)}
HIGH_TURBIDITY = {"turbidity": (56, 75)}
CRITICAL = {
    "ph": (5.4, 6.2), "oxygen": (2.4, 3.8), "turbidity": (55, 90),
    "temperature": (30, 34), "ammonia": (0.55, 0.9), "nitrite": (0.35, 0.7),
}
PROBLEMS = {
    "pond-002": (16, LOW_OXYGEN),
    "pond-003": (19, CRITICAL),
    "pond-005": (16, HIGH_TURBIDITY),
    "pond-006": (19, CRITICAL),
}
HOURS = 24
# El pronostico necesita dos dias de lecturas para conocer un estanque.
HOURS_WITH_FORECAST = 78


def _demo_values(random: Random, pond_id: str, hour: int, moment: datetime) -> Dict[str, float]:
    """`hour` va de 0 a 23 en el ultimo dia; antes de eso es negativa."""
    since, changes = PROBLEMS.get(pond_id, (HOURS, {}))
    day = sin(2 * pi * (moment.hour + moment.minute / 60 + LOCAL_UTC_OFFSET - 9.5) / 24)
    values = {}
    for key, (center, swing, noise) in NORMAL_WATER.items():
        value = center + swing * day + random.gauss(0, noise)
        if hour >= since and key in changes:
            value = random.uniform(*changes[key])
        values[key] = round(max(value, 0.0), 3 if key in ("ammonia", "nitrite") else 2)
    return {**values, "dissolved_oxygen": values["oxygen"]}


def _seed_ponds(store: Dict[str, Any], ponds: List[tuple]) -> None:
    now = clock.utc_now()
    for pond_id, name, location in ponds:
        # Mismos numeros en cada arranque: la demostracion no cambia sola.
        random = Random(pond_id)
        rows = []
        hours = HOURS_WITH_FORECAST if settings.use_ml_model else HOURS
        for hour in range(HOURS - hours, HOURS):
            moment = now - timedelta(hours=HOURS - 1 - hour)
            data = {"pond_id": pond_id, **_demo_values(random, pond_id, hour, moment)}
            number = "{0}-{1}".format(pond_id, len(rows) + 1)
            rows.append(measurement_view(number, clock.iso(moment), data, analyze_measurement(data)))
        latest = rows[-1]
        store["measurements"][pond_id] = rows
        store["ponds"][pond_id] = {
            "id": pond_id,
            "pond_id": pond_id,
            "name": name,
            "location": location,
            "status": latest["status"],
            "system_state": latest["status"],
            "operational_status": "active",
            "last_update": latest["timestamp"],
            "last_measurement": latest["timestamp"],
        }


def _seed_alerts(store: Dict[str, Any], specs: List[tuple]) -> None:
    for number, pond_id, title, message, advice in specs:
        since = PROBLEMS[pond_id][0]
        rows = store["measurements"][pond_id][since - HOURS:]
        worst = max(rows, key=lambda row: row["score"])
        store["alerts"].append(
            {
                "id": "alert-{0:03d}".format(number),
                "pond_id": pond_id,
                "title": title,
                "message": message,
                "severity": worst["severity"],
                "status": "active",
                "resolved": False,
                "resolved_at": None,
                "resolved_by": None,
                "outcome": None,
                "occurrences": len(rows),
                "created_at": rows[0]["timestamp"],
                "timestamp": rows[-1]["timestamp"],
                "recommendations": advice,
                "causes": [],
                "anomaly_score": worst["score"],
                "score": worst["score"],
            }
        )


def _seed_devices(store: Dict[str, Any], specs: List[tuple]) -> None:
    now = clock.utc_now()
    for device_id, pond_id, name, status, battery, offset_hours in specs:
        last_seen = now - timedelta(hours=offset_hours)
        is_online = status == "online"
        latest = store["measurements"][pond_id][-1]
        reading = {
            "ai_system_state": latest["status"],
            "ai_risk_level": latest["severity"],
            "ai_risk_value": latest["score"],
            "ai_confidence": None,
        }
        store["devices"].append(
            {
                **new_device(device_id, pond_id, name),
                "status": status,
                "battery": battery,
                "battery_percent": battery,
                "is_online": is_online,
                "hardware": "AquaGuardian Edge v2",
                "firmware": "mvp-1.0.0",
                "location": store["ponds"][pond_id]["location"],
                "notes": "Sensor de demostración",
                "last_seen": clock.iso(last_seen),
                "last_seen_at": clock.iso(last_seen),
                "last_sync_at": clock.iso(last_seen),
                **reading,
            }
        )
        store["device_history"][device_id] = [
            {
                "ts": clock.iso(last_seen - timedelta(hours=hour)),
                "battery_percent": min(battery + hour // 2, 100),
                "is_online": True if hour else is_online,
                **reading,
            }
            for hour in range(HOURS)
        ]


def seed_demo_data() -> None:
    if USER_DATA:
        return

    admin = get_user_store("dev-admin")
    _seed_ponds(admin, [
        ("pond-001", "Estanque Principal", "Zona Norte"),
        ("pond-002", "Estanque Juveniles", "Zona Sur"),
        ("pond-003", "Estanque Experimental", "Laboratorio"),
    ])
    _seed_alerts(admin, [
        (1, "pond-002", "Oxígeno disuelto bajo", "El oxígeno disuelto está por debajo del mínimo recomendado.",
         ["Revisar aireadores.", "Tomar una nueva medición en 30 minutos."]),
        (2, "pond-003", "Condición crítica detectada", "Se detectaron valores anormales de pH, turbidez y oxígeno.",
         ["Activar aireadores y reducir alimentación temporalmente.", "Tomar una nueva medición en 30 minutos."]),
    ])
    _seed_devices(admin, [
        ("edge-001", "pond-001", "Sensor Principal", "online", 87, 0),
        ("edge-002", "pond-002", "Sensor Juveniles", "online", 74, 0),
        ("edge-003", "pond-003", "Sensor Experimental", "offline", 12, 3),
    ])

    finca = get_user_store("user-finca")
    _seed_ponds(finca, [
        ("pond-004", "Estanque Tilapia Norte", "Finca Demo Norte"),
        ("pond-005", "Estanque Camarón Sur", "Finca Demo Sur"),
    ])
    _seed_alerts(finca, [
        (3, "pond-005", "Turbidez alta", "La turbidez está por encima del rango esperado.",
         ["Revisar sólidos suspendidos y filtros.", "Tomar una nueva medición en 30 minutos."]),
    ])
    _seed_devices(finca, [
        ("finca-edge-001", "pond-004", "Sensor Finca Norte", "online", 92, 0),
        ("finca-edge-002", "pond-005", "Sensor Finca Sur", "online", 69, 1),
    ])

    tecnico = get_user_store("user-tecnico")
    _seed_ponds(tecnico, [("pond-006", "Estanque Auditoría", "Visita Técnica")])
    _seed_alerts(tecnico, [
        (4, "pond-006", "Revisión urgente", "Lecturas críticas detectadas durante la visita técnica.",
         ["Activar aireadores y reducir alimentación temporalmente.", "Tomar una nueva medición en 30 minutos."]),
    ])
    _seed_devices(tecnico, [("tech-edge-001", "pond-006", "Sensor Técnico Portátil", "online", 56, 0)])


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
