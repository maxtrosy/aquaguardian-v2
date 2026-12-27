"""Operaciones sobre estanques, lecturas, alertas y configuracion.

Es el unico lugar que sabe si los datos estan en la base o en memoria, y el que
decide cuando se guarda: cada operacion se guarda completa o no se guarda.
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import Conflict, Invalid, NotAllowed, NotFound
from app.db.session import transaction
from app.repositories import (
    alerts_repository, audit_logs_repository, devices_repository, measurements_repository, ponds_repository,
)
from app.schemas.measurement import MeasurementCreate
from app.schemas.pond import PondCreate, PondUpdate
from app.schemas.settings import SettingsPayload
from app.services import alert_service as memory_alerts
from app.services import demo_store, reading_service, settings_service
from app.services import pond_service as memory_ponds
from app.services.anomaly_service import NORMAL_TEXT, RULES_THRESHOLD, RULES_VERSION


@dataclass(frozen=True)
class PondAccess:
    owner_id: str
    can_write: bool


def use_database(db: Optional[Session]) -> bool:
    return settings.database_enabled and db is not None


def _database(db: Optional[Session]) -> Optional[Session]:
    return db if use_database(db) else None


def storage_name() -> str:
    return "database" if settings.database_enabled else "in-memory"


# ── Estanques ────────────────────────────────────────────────────────────────

def pond_access(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False) -> Optional[PondAccess]:
    """Que puede hacer una persona con un estanque, o None si no lo puede ver."""
    if use_database(db):
        found = ponds_repository.get_access(db, user_id, pond_id, is_admin=is_admin)
    else:
        found = memory_ponds.get_access(user_id, pond_id)
    return PondAccess(owner_id=found[0], can_write=found[1] == "write") if found else None


def list_ponds(user_id: str, db: Optional[Session] = None, is_admin: bool = False) -> List[Dict[str, Any]]:
    if use_database(db):
        return ponds_repository.list_ponds(db, user_id, is_admin=is_admin)
    return memory_ponds.list_ponds(user_id)


def get_pond(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    if use_database(db):
        row = ponds_repository.get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
        return ponds_repository.pond_to_dict(row) if row else None
    return memory_ponds.get_pond(user_id, pond_id)


def create_pond(user_id: str, payload: PondCreate, db: Optional[Session] = None) -> Dict[str, Any]:
    """El ID es unico en todo el sistema, no solo entre los estanques de cada persona."""
    if not use_database(db):
        if demo_store.owner_of(payload.pond_id):
            raise ValueError("Pond already exists")
        return memory_ponds.create_pond(user_id, payload)
    if ponds_repository.pond_id_taken(db, payload.pond_id):
        raise ValueError("Pond already exists")
    try:
        with transaction(db):
            return ponds_repository.pond_to_dict(ponds_repository.create_pond(db, user_id, payload))
    except IntegrityError:
        raise ValueError("Pond already exists")


def update_pond(
    user_id: str, pond_id: str, payload: PondUpdate, db: Optional[Session] = None, is_admin: bool = False
) -> Optional[Dict[str, Any]]:
    data = payload.model_dump(exclude_unset=True)
    if not use_database(db):
        return memory_ponds.update_pond(user_id, pond_id, data)
    with transaction(db):
        pond = ponds_repository.get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
        return ponds_repository.pond_to_dict(ponds_repository.update_pond(db, pond, data)) if pond else None


def delete_pond(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False) -> bool:
    if not use_database(db):
        return memory_ponds.delete_pond(user_id, pond_id)
    with transaction(db):
        pond = ponds_repository.get_pond_by_id(db, user_id, pond_id, is_admin=is_admin, lock=True)
        if not pond:
            return False
        detail = {"name": pond.name, "owner": pond.user_id}
        ponds_repository.delete_pond(db, pond)
        audit_logs_repository.create_audit_log(db, user_id, "admin_delete_pond", "pond", pond_id, detail)
        return True


# ── Lecturas ─────────────────────────────────────────────────────────────────

def get_pond_history(pond_id: str, limit: Optional[int] = None, db: Optional[Session] = None) -> List[Dict[str, Any]]:
    if use_database(db):
        return measurements_repository.list_history(db, pond_id, limit=limit)
    return memory_ponds.get_history(pond_id, limit=limit)


def _status(pond: Dict[str, Any], latest: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if latest:
        return {**pond, **latest, "last_update": latest["timestamp"], "last_measurement": latest["timestamp"]}
    empty = dict.fromkeys(
        ("temperature", "ph", "oxygen", "dissolved_oxygen", "turbidity", "nitrite", "ammonia", "last_measurement")
    )
    return {
        **pond,
        **empty,
        "timestamp": pond["last_update"],
        "created_at": pond["last_update"],
        "score": 0,
        "anomaly_score": 0,
        "risk_score": 0,
        "threshold": RULES_THRESHOLD,
        "is_anomaly": False,
        "severity": "normal",
        "model_version": RULES_VERSION,
        "recommendations": [NORMAL_TEXT[1]],
    }


def list_statuses(
    user_id: str, db: Optional[Session] = None, is_admin: bool = False, pond_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    if use_database(db):
        return [
            _status(
                ponds_repository.pond_to_dict(pond),
                measurements_repository.measurement_to_dict(latest) if latest else None,
            )
            for pond, latest in measurements_repository.ponds_with_latest(db, user_id, is_admin, pond_id)
        ]
    ponds = [pond for pond in memory_ponds.list_ponds(user_id) if pond_id in (None, pond["pond_id"])]
    return [_status(pond, next(iter(memory_ponds.get_history(pond["pond_id"], limit=1)), None)) for pond in ponds]


def get_pond_status(user_id: str, pond_id: str, db: Optional[Session] = None, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    return next(iter(list_statuses(user_id, db=db, is_admin=is_admin, pond_id=pond_id)), None)


def create_measurement(
    user_id: str,
    payload: MeasurementCreate,
    db: Optional[Session] = None,
    is_admin: bool = False,
    notify: Optional[Callable] = None,
) -> Dict[str, Any]:
    """Guarda la lectura que escribio una persona."""
    if use_database(db):
        with transaction(db):
            # El bloqueo evita que dos lecturas simultaneas abran dos alertas.
            pond = ponds_repository.get_pond_by_id(db, user_id, payload.pond_id, is_admin=is_admin, lock=True)
            if not pond:
                raise NotFound("Pond not found")
            device = devices_repository.get_in_pond(db, pond.pond_id, payload.device_id) if payload.device_id else None
            _require_device(payload, device)
            store = reading_service.DatabaseStore(db, pond, device)
            outcome = reading_service.save(store, [payload])
            owner = store.owner() if outcome.to_notify else None
    else:
        pond = memory_ponds.get_pond(user_id, payload.pond_id)
        if not pond:
            raise NotFound("Pond not found")
        device = demo_store.find_device(payload.device_id) if payload.device_id else None
        _require_device(payload, device if device and device["pond_id"] == payload.pond_id else None)
        store = reading_service.MemoryStore(pond, device)
        outcome = reading_service.save(store, [payload])
        owner = store.owner() if outcome.to_notify else None
    if outcome.to_notify:
        reading_service.notify_owner(notify, store, owner, outcome.to_notify)
    if outcome.results[0] is None:
        raise Conflict("Reading already saved")
    return outcome.results[0]


def _require_device(payload: MeasurementCreate, device: Any) -> None:
    if payload.device_id and device is None:
        raise Invalid("Device does not belong to this pond")


# ── Alertas ──────────────────────────────────────────────────────────────────

def list_alerts(
    user_id: str,
    db: Optional[Session] = None,
    is_admin: bool = False,
    pond_id: Optional[str] = None,
    severity: Optional[str] = None,
    resolved: Optional[bool] = None,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    severity = severity.strip().lower() if severity else None
    if use_database(db):
        return alerts_repository.list_alerts(
            db, user_id, is_admin=is_admin, pond_id=pond_id, severity=severity, resolved=resolved, limit=limit
        )
    visible = [item for item in memory_ponds.visible_pond_ids(user_id) if pond_id in (None, item)]
    return memory_alerts.list_alerts(visible, severity=severity, resolved=resolved, limit=limit)


def resolve_alert(
    user_id: str, alert_id: str, db: Optional[Session] = None, is_admin: bool = False, outcome: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Cierra la alerta, o corrige como termino. None si la persona no la puede ver."""
    if not use_database(db):
        rows = memory_alerts.list_alerts(memory_ponds.visible_pond_ids(user_id))
        alert = next((item for item in rows if item["id"] == alert_id), None)
        if alert is None:
            return None
        require_write(pond_access(user_id, alert["pond_id"]))
        return memory_alerts.resolve(alert, user_id, outcome)
    with transaction(db):
        row = alerts_repository.get_alert(db, user_id, alert_id, is_admin=is_admin)
        if row is None:
            return None
        require_write(pond_access(user_id, row.pond_id, db=db, is_admin=is_admin))
        return alerts_repository.alert_to_dict(alerts_repository.resolve(db, row, user_id, outcome))


def require_write(access: Optional[PondAccess]) -> None:
    if not (access and access.can_write):
        raise NotAllowed("You only have read access to this pond")


# ── Configuracion ────────────────────────────────────────────────────────────

def _save_settings(db: Optional[Session], change: Callable, *args: Any) -> Dict[str, Any]:
    if not use_database(db):
        return change(*args, None)
    with transaction(db):
        return change(*args, db)


def get_general_settings(user_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    return settings_service.get_general(user_id, _database(db))


def update_general_settings(user_id: str, payload: SettingsPayload, db: Optional[Session] = None) -> Dict[str, Any]:
    return _save_settings(db, settings_service.update_general, user_id, payload)


def get_pond_settings(owner_id: str, pond_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    return settings_service.get_for_pond(owner_id, pond_id, _database(db))


def update_pond_settings(owner_id: str, pond_id: str, payload: SettingsPayload, db: Optional[Session] = None) -> Dict[str, Any]:
    return _save_settings(db, settings_service.update_for_pond, owner_id, pond_id, payload)


def remove_pond_settings(owner_id: str, pond_id: str, db: Optional[Session] = None) -> Dict[str, Any]:
    return _save_settings(db, settings_service.remove_for_pond, owner_id, pond_id)
