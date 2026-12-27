"""Estanques y lecturas en memoria. Mismas reglas que los repositorios."""

from bisect import bisect_right
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from app.core import clock
from app.ml.features import VARIABLES
from app.schemas.pond import PondCreate
from app.services import demo_store


def _assignments(user_id: str) -> Dict[str, str]:
    """pond_id -> rol, de los estanques ajenos que se le asignaron a esta persona."""
    user = demo_store.get_user_by_id(user_id) or {}
    return {item["pond_id"]: item["role"] for item in user.get("pond_assignments", [])}


def visible_pond_ids(user_id: str) -> List[str]:
    return list(dict.fromkeys([*demo_store.get_user_store(user_id)["ponds"], *_assignments(user_id)]))


def get_access(user_id: str, pond_id: str) -> Optional[Tuple[str, str]]:
    """(dueno, "write" o "read"), o None si la persona no puede ver el estanque."""
    if pond_id in demo_store.get_user_store(user_id)["ponds"]:
        return user_id, "write"
    role = _assignments(user_id).get(pond_id)
    if role is None:
        return None
    return demo_store.owner_of(pond_id), "read" if role == "viewer" else "write"


def _store_of(pond_id: str) -> Dict[str, Any]:
    return demo_store.USER_DATA[demo_store.owner_of(pond_id)]


def get_pond(user_id: str, pond_id: str) -> Optional[Dict[str, Any]]:
    return _store_of(pond_id)["ponds"][pond_id] if get_access(user_id, pond_id) else None


def list_ponds(user_id: str) -> List[Dict[str, Any]]:
    return [_store_of(pond_id)["ponds"][pond_id] for pond_id in visible_pond_ids(user_id)]


def create_pond(user_id: str, payload: PondCreate) -> Dict[str, Any]:
    store = demo_store.get_user_store(user_id)
    status = payload.status or "active"
    state = "normal" if status in ("active", "inactive") else status
    pond = {
        "id": payload.pond_id,
        "pond_id": payload.pond_id,
        "name": payload.name or payload.pond_id,
        "location": payload.location,
        "status": state,
        "system_state": state,
        "operational_status": "inactive" if status == "inactive" else "active",
        "last_update": clock.iso(clock.utc_now()),
        "last_measurement": None,
    }
    store["ponds"][payload.pond_id] = pond
    store["measurements"][payload.pond_id] = []
    return pond


def update_pond(user_id: str, pond_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    pond = get_pond(user_id, pond_id)
    if not pond:
        return None
    for field in ("name", "location"):
        if data.get(field) is not None:
            pond[field] = data[field]
    status = data.get("status")
    if status in ("active", "inactive"):
        pond["operational_status"] = status
    elif status is not None:
        pond["status"] = pond["system_state"] = status
    return pond


def delete_pond(user_id: str, pond_id: str) -> bool:
    if not get_access(user_id, pond_id):
        return False
    store = _store_of(pond_id)
    for name in ("ponds", "measurements", "settings"):
        store[name].pop(pond_id, None)
    for name in ("alerts", "devices"):
        store[name][:] = [item for item in store[name] if item["pond_id"] != pond_id]
    for user in demo_store.USERS.values():
        user["pond_assignments"] = [i for i in user.get("pond_assignments", []) if i["pond_id"] != pond_id]
    return True


def get_history(pond_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    rows = _store_of(pond_id)["measurements"].get(pond_id, [])
    return rows[-limit:] if limit else rows


def recent_values(owner_id: str, pond_id: str, since: datetime) -> List[Tuple[datetime, Tuple[Optional[float], ...]]]:
    """(fecha, valores) de las lecturas desde `since`, de la mas vieja a la mas nueva."""
    rows = demo_store.get_user_store(owner_id)["measurements"].get(pond_id, [])
    dated = ((clock.parse(row["timestamp"]), row) for row in rows)
    return [(moment, tuple(row[name] for name in VARIABLES)) for moment, row in dated if moment >= since]


def saved_moments(device_id: str) -> Set[datetime]:
    return {
        clock.parse(row["timestamp"])
        for data in demo_store.USER_DATA.values() for rows in data["measurements"].values() for row in rows
        if row["device_id"] == device_id
    }


def record_measurement(
    owner_id: str, data: Dict[str, Any], analysis: Dict[str, Any], moment: datetime, device_id: Optional[str] = None
) -> Dict[str, Any]:
    pond_id = data["pond_id"]
    rows = demo_store.get_user_store(owner_id)["measurements"].setdefault(pond_id, [])
    measurement = demo_store.measurement_view(
        "{0}-{1}".format(pond_id, len(rows) + 1), clock.iso(moment), data, analysis, device_id
    )
    measurement["created_at"] = clock.iso(clock.utc_now())
    # Una lectura atrasada va en su sitio, no al final.
    rows.insert(bisect_right([clock.parse(row["timestamp"]) for row in rows], moment), measurement)
    return measurement
