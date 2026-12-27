"""Sensores: quien los ve, quien los registra, sus claves y lo que mandan.

La clave de un sensor solo sirve para agregar lecturas a su estanque. No entra a la
aplicacion ni lee nada, asi que perder un nodo no expone la cuenta de nadie.
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import Conflict, NotFound
from app.core.security import device_key_hash, new_device_key
from app.db.session import transaction
from app.repositories import devices_repository, ponds_repository
from app.schemas.device import DeviceCreate, DeviceUpdate
from app.schemas.measurement import SensorReading
from app.services import demo_store, reading_service
from app.services import pond_service as memory_ponds
from app.services.admin_service import audit
from app.services.data_service import pond_access, require_write, use_database


@dataclass(frozen=True)
class Sensor:
    device_id: str
    pond_id: str


# ── Consulta ─────────────────────────────────────────────────────────────────

def list_devices(user_id: str, db: Optional[Session] = None, is_admin: bool = False) -> List[Dict[str, Any]]:
    if use_database(db):
        return devices_repository.list_devices(db, user_id, is_admin=is_admin)
    visible = set(memory_ponds.visible_pond_ids(user_id))
    return [d for data in demo_store.USER_DATA.values() for d in data["devices"] if d["pond_id"] in visible]


def get_device(user_id: str, device_id: str, db: Optional[Session] = None, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    if use_database(db):
        return devices_repository.get_device(db, user_id, device_id, is_admin=is_admin)
    return next((d for d in list_devices(user_id) if d["device_id"] == device_id), None)


def get_history(
    user_id: str, device_id: str, limit: int = 200, db: Optional[Session] = None, is_admin: bool = False
) -> Optional[List[Dict[str, Any]]]:
    device = get_device(user_id, device_id, db=db, is_admin=is_admin)
    if device is None:
        return None
    if use_database(db):
        # La base solo guarda la ultima senal de cada sensor: es lo unico que se puede mostrar.
        return [{
            "ts": device["last_seen"],
            "battery_percent": device["battery_percent"],
            "is_online": device["is_online"],
            "ai_system_state": None,
            "ai_risk_level": None,
            "ai_risk_value": None,
            "ai_confidence": None,
        }] if device["last_seen"] else []
    history = demo_store.USER_DATA[demo_store.owner_of(device["pond_id"])]["device_history"]
    return history.get(device_id, [])[:limit]


# ── Registro y claves ────────────────────────────────────────────────────────

def _hint(key: str) -> str:
    return key[-4:]


def _writable_owner(user_id: str, pond_id: str, db: Optional[Session], is_admin: bool) -> str:
    access = pond_access(user_id, pond_id, db=db, is_admin=is_admin)
    if access is None:
        raise NotFound("Pond not found")
    require_write(access)
    return access.owner_id


def create(
    user_id: str, payload: DeviceCreate, db: Optional[Session] = None, is_admin: bool = False
) -> Tuple[Dict[str, Any], str]:
    """El sensor y su clave completa: es la unica vez que se puede ver."""
    owner_id = _writable_owner(user_id, payload.pond_id, db, is_admin)
    key, name = new_device_key(), payload.name or payload.device_id
    detail = {"pond_id": payload.pond_id}
    if not use_database(db):
        if any(d["device_id"] == payload.device_id for data in demo_store.USER_DATA.values() for d in data["devices"]):
            raise Conflict("Device already exists")
        device = demo_store.new_device(payload.device_id, payload.pond_id, name)
        demo_store.get_user_store(owner_id)["devices"].append(device)
        _set_memory_key(device, key)
        audit(None, user_id, "create_device", "device", payload.device_id, detail)
        return device, key
    if devices_repository.device_id_taken(db, payload.device_id):
        raise Conflict("Device already exists")
    try:
        with transaction(db):
            row = devices_repository.create_device(db, owner_id, payload.device_id, payload.pond_id, name)
            devices_repository.set_key(db, row, device_key_hash(key), _hint(key))
            audit(db, user_id, "create_device", "device", payload.device_id, detail)
            return devices_repository.device_to_dict(row), key
    except IntegrityError:
        raise Conflict("Device already exists")


def _set_memory_key(device: Dict[str, Any], key: Optional[str]) -> None:
    demo_store.set_device_key(device["device_id"], device_key_hash(key) if key else None)
    device.update(
        has_key=key is not None,
        key_hint=_hint(key) if key else None,
        key_created_at=clock.iso(clock.utc_now()) if key else None,
    )


def _change(
    user_id: str, device_id: str, db: Optional[Session], is_admin: bool, action: str,
    in_database: Callable, in_memory: Callable, detail: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Un cambio a un sensor que la persona puede ver y cuyo estanque puede modificar."""
    if not use_database(db):
        device = get_device(user_id, device_id)
        if device is None:
            raise NotFound("Device not found")
        _writable_owner(user_id, device["pond_id"], None, is_admin)
        in_memory(device)
        audit(None, user_id, action, "device", device_id, detail)
        return device
    with transaction(db):
        row = devices_repository.find_device(db, user_id, device_id, is_admin=is_admin)
        if row is None:
            raise NotFound("Device not found")
        _writable_owner(user_id, row.pond_id, db, is_admin)
        result = devices_repository.device_to_dict(row)
        in_database(row)
        audit(db, user_id, action, "device", device_id, detail)
        return result if action == "delete_device" else devices_repository.device_to_dict(row)


def change_key(
    user_id: str, device_id: str, db: Optional[Session] = None, is_admin: bool = False, revoke: bool = False
) -> Tuple[Dict[str, Any], Optional[str]]:
    """Una clave nueva, o ninguna. La anterior deja de servir en el acto."""
    key = None if revoke else new_device_key()
    device = _change(
        user_id, device_id, db, is_admin, "revoke_device_key" if revoke else "change_device_key",
        lambda row: devices_repository.set_key(
            db, row, device_key_hash(key) if key else None, _hint(key) if key else None
        ),
        lambda device: _set_memory_key(device, key),
    )
    return device, key


def update(
    user_id: str, device_id: str, payload: DeviceUpdate, db: Optional[Session] = None, is_admin: bool = False
) -> Dict[str, Any]:
    """Cambia el nombre o el estanque. Lo que ya midio se queda en el estanque donde lo midio."""
    changes = {field: value for field, value in payload.model_dump().items() if value is not None}
    owner_id = _writable_owner(user_id, payload.pond_id, db, is_admin) if payload.pond_id else None

    def in_database(row) -> None:
        for field, value in changes.items():
            setattr(row, field, value)
        row.user_id = owner_id or row.user_id
        db.flush()

    def in_memory(device: Dict[str, Any]) -> None:
        old_owner = demo_store.owner_of(device["pond_id"])
        device.update(changes)
        if owner_id and owner_id != old_owner:
            demo_store.USER_DATA[old_owner]["devices"].remove(device)
            demo_store.get_user_store(owner_id)["devices"].append(device)

    return _change(user_id, device_id, db, is_admin, "update_device", in_database, in_memory, changes)


def delete(user_id: str, device_id: str, db: Optional[Session] = None, is_admin: bool = False) -> None:
    """Quita el sensor. Sus lecturas se quedan."""
    def in_memory(device: Dict[str, Any]) -> None:
        demo_store.set_device_key(device_id, None)
        demo_store.USER_DATA[demo_store.owner_of(device["pond_id"])]["devices"].remove(device)

    _change(user_id, device_id, db, is_admin, "delete_device", lambda row: db.delete(row), in_memory)


# ── Lo que manda un sensor ───────────────────────────────────────────────────

def find_by_key(key: str, db: Optional[Session] = None) -> Optional[Sensor]:
    key_hash = device_key_hash(key)
    if use_database(db):
        row = devices_repository.get_by_key_hash(db, key_hash)
        return Sensor(row.device_id, row.pond_id) if row else None
    device = demo_store.device_with_key(key_hash)
    return Sensor(device["device_id"], device["pond_id"]) if device else None


def save_readings(
    sensor: Sensor, readings: Sequence[SensorReading], db: Optional[Session] = None, notify: Optional[Callable] = None
) -> Dict[str, Any]:
    """Guarda juntas las lecturas de un envio. Las que ya estaban se cuentan y no se repiten."""
    if use_database(db):
        with transaction(db):
            pond = ponds_repository.lock_pond(db, sensor.pond_id)
            device = devices_repository.get_in_pond(db, sensor.pond_id, sensor.device_id)
            if not (pond and device):
                raise NotFound("Device not found")
            store = reading_service.DatabaseStore(db, pond, device)
            outcome = reading_service.save(store, readings)
            owner = store.owner() if outcome.to_notify else None
    else:
        pond = demo_store.USER_DATA[demo_store.owner_of(sensor.pond_id)]["ponds"][sensor.pond_id]
        store = reading_service.MemoryStore(pond, demo_store.find_device(sensor.device_id))
        outcome = reading_service.save(store, readings)
        owner = store.owner() if outcome.to_notify else None
    if outcome.to_notify:
        reading_service.notify_owner(notify, store, owner, outcome.to_notify)
    saved = [result for result in outcome.results if result]
    return {
        "saved": len(saved),
        "repeated": len(outcome.results) - len(saved),
        "pond_status": store.pond_status(),
    }
