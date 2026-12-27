"""Configuracion: valores generales de una persona y valores propios de un estanque.

El analisis de una lectura siempre usa la configuracion del dueno del estanque,
sin importar quien la edito o quien envio la lectura.
"""

from datetime import datetime
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.core import clock
from app.repositories import settings_repository
from app.schemas.settings import SettingsPayload
from app.services import demo_store
from app.services.anomaly_service import DEFAULT_RULE_THRESHOLDS


# pond_id reservado donde se guardan los valores generales de cada persona.
GLOBAL_POND_ID = "__global__"

DEFAULTS: Dict[str, Any] = {
    **DEFAULT_RULE_THRESHOLDS,
    "inference_frequency": 15,
    "auto_alerts": True,
    "email_notifications": False,
}

# Nombres anidados que usa la interfaz -> nombre guardado.
NESTED_NAMES = {
    "thresholds": {
        "phMin": "ph_min", "phMax": "ph_max", "tempMin": "temperature_min", "tempMax": "temperature_max",
        "turbidityMax": "turbidity_max", "oxygenMin": "oxygen_min",
    },
    "aiConfig": {"inferenceFrequency": "inference_frequency"},
    "notifications": {"autoAlerts": "auto_alerts", "emailNotifications": "email_notifications"},
}

Stored = Optional[Tuple[Dict[str, Any], datetime]]


# ── Almacenamiento (base de datos o memoria) ─────────────────────────────────

def _load(owner_id: str, pond_id: str, db: Optional[Session]) -> Stored:
    if db is not None:
        return settings_repository.load(db, owner_id, pond_id)
    return demo_store.get_user_store(owner_id)["settings"].get(pond_id)


def _save(owner_id: str, pond_id: str, values: Dict[str, Any], db: Optional[Session]) -> None:
    if db is not None:
        settings_repository.save(db, owner_id, pond_id, values)
    else:
        demo_store.get_user_store(owner_id)["settings"][pond_id] = (values, clock.utc_now())


# ── Reglas ───────────────────────────────────────────────────────────────────

def _changes(payload: SettingsPayload) -> Dict[str, Any]:
    data = payload.model_dump(exclude_unset=True)
    changes = {}
    for group, names in NESTED_NAMES.items():
        for name, value in (data.pop(group, None) or {}).items():
            changes[names[name]] = value
    changes.update(data)
    return {key: value for key, value in changes.items() if value is not None}


def _apply(current: Dict[str, Any], payload: SettingsPayload) -> Dict[str, Any]:
    """Se valida el resultado: un cambio parcial puede cruzarse con lo ya guardado."""
    values = {**current, **_changes(payload)}
    for low, high in (("ph_min", "ph_max"), ("temperature_min", "temperature_max")):
        if values[low] >= values[high]:
            raise ValueError("{0} must be lower than {1}".format(low, high))
    return values


def _response(pond_id: str, values: Dict[str, Any], updated_at: Optional[datetime]) -> Dict[str, Any]:
    nested = {
        group: {name: values[key] for name, key in names.items()} for group, names in NESTED_NAMES.items()
    }
    return {"pond_id": pond_id, "updated_at": clock.iso(updated_at), **values, **nested}


# ── API ──────────────────────────────────────────────────────────────────────

def _general(owner_id: str, db: Optional[Session]) -> Tuple[Dict[str, Any], Optional[datetime]]:
    return _load(owner_id, GLOBAL_POND_ID, db) or (dict(DEFAULTS), None)


def get_general(owner_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    return _response(GLOBAL_POND_ID, *_general(owner_id, db))


def update_general(owner_id: str, payload: SettingsPayload, db: Optional[Session] = None) -> Dict[str, Any]:
    _save(owner_id, GLOBAL_POND_ID, _apply(_general(owner_id, db)[0], payload), db)
    return get_general(owner_id, db)


def effective_values(owner_id: str, pond_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    return (_load(owner_id, pond_id, db) or _general(owner_id, db))[0]


def get_for_pond(owner_id: str, pond_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    general, own = _general(owner_id, db), _load(owner_id, pond_id, db)
    return {
        "scope": "pond",
        "pond_id": pond_id,
        "global": _response(GLOBAL_POND_ID, *general),
        "override": _response(pond_id, *own) if own else None,
        "effective": _response(pond_id, *(own or general)),
    }


def update_for_pond(owner_id: str, pond_id: str, payload: SettingsPayload, db: Optional[Session] = None) -> Dict[str, Any]:
    _save(owner_id, pond_id, _apply(effective_values(owner_id, pond_id, db), payload), db)
    return get_for_pond(owner_id, pond_id, db)


def remove_for_pond(owner_id: str, pond_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    if db is not None:
        settings_repository.remove(db, owner_id, pond_id)
    else:
        demo_store.get_user_store(owner_id)["settings"].pop(pond_id, None)
    return get_for_pond(owner_id, pond_id, db)
