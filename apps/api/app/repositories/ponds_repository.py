from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.core import clock
from app.models.alert import Alert
from app.models.device import Device
from app.models.measurement import Measurement
from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment
from app.models.recommendation import Recommendation
from app.models.settings import PondSettings


def pond_to_dict(pond: Pond) -> Dict[str, Any]:
    timestamp = clock.iso(pond.last_update)
    return {
        "id": pond.pond_id,
        "pond_id": pond.pond_id,
        "name": pond.name,
        "location": pond.location,
        "status": pond.status,
        "system_state": pond.status,
        "operational_status": "inactive" if pond.status == "inactive" else "active",
        "last_update": timestamp,
        "last_measurement": timestamp,
    }


# ── Quien puede ver que ──────────────────────────────────────────────────────

def accessible_pond_ids(user_id: str, is_admin: bool = False):
    """Subconsulta con los estanques que una persona puede ver.

    Un administrador los ve todos; los demas, los propios y los asignados.
    Alertas, sensores y lecturas se filtran siempre con esta misma regla.
    """
    query = select(Pond.pond_id)
    if is_admin:
        return query
    assigned = select(PondAssignment.pond_id).where(PondAssignment.user_id == user_id)
    return query.where(or_(Pond.user_id == user_id, Pond.pond_id.in_(assigned)))


def _accessible(db: Session, user_id: str, is_admin: bool):
    return db.query(Pond).filter(Pond.pond_id.in_(accessible_pond_ids(user_id, is_admin)))


def list_ponds(db: Session, user_id: str, is_admin: bool = False) -> List[Dict[str, Any]]:
    return [pond_to_dict(row) for row in _accessible(db, user_id, is_admin).order_by(Pond.pond_id.asc())]


def get_pond_by_id(
    db: Session, user_id: str, pond_id: str, is_admin: bool = False, lock: bool = False
) -> Optional[Pond]:
    query = _accessible(db, user_id, is_admin).filter(Pond.pond_id == pond_id)
    return (query.with_for_update() if lock else query).first()


def get_access(db: Session, user_id: str, pond_id: str, is_admin: bool = False) -> Optional[Tuple[str, str]]:
    """(dueno, "write" o "read"), o None si la persona no puede ver el estanque."""
    pond = get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
    if pond is None:
        return None
    if is_admin or pond.user_id == user_id:
        return pond.user_id, "write"
    role = (
        db.query(PondAssignment.role)
        .filter(PondAssignment.user_id == user_id, PondAssignment.pond_id == pond_id)
        .scalar()
    )
    return pond.user_id, "read" if role == "viewer" else "write"


def lock_pond(db: Session, pond_id: str) -> Optional[Pond]:
    """El estanque, reservado hasta que se guarde. Para un sensor, que no es una persona con permisos."""
    return db.query(Pond).filter(Pond.pond_id == pond_id).with_for_update().first()


def pond_id_taken(db: Session, pond_id: str) -> bool:
    return db.query(Pond.id).filter(Pond.pond_id == pond_id).first() is not None


def list_pond_names(db: Session, owner_id: Optional[str] = None) -> List[Tuple[str, str, str]]:
    """(pond_id, nombre, dueno) de todos los estanques, o solo de los de una persona."""
    query = db.query(Pond.pond_id, Pond.name, Pond.user_id)
    if owner_id is not None:
        query = query.filter(Pond.user_id == owner_id)
    return [tuple(row) for row in query.order_by(Pond.pond_id.asc())]


# ── Cambios (guarda quien llama) ─────────────────────────────────────────────

def create_pond(db: Session, user_id: str, payload: Any) -> Pond:
    now = clock.utc_now()
    pond = Pond(
        pond_id=payload.pond_id,
        user_id=user_id,
        name=payload.name or payload.pond_id,
        location=payload.location,
        status="normal" if payload.status in (None, "active") else payload.status,
        last_update=now,
        created_at=now,
        updated_at=now,
    )
    db.add(pond)
    db.flush()
    return pond


def record_reading(pond: Pond, status: str, moment: datetime) -> None:
    """Como quedo el estanque con su lectura mas nueva."""
    pond.status = status
    pond.last_update = moment
    pond.updated_at = clock.utc_now()


def update_pond(db: Session, pond: Pond, data: Dict[str, Any]) -> Pond:
    for field in ("name", "location"):
        if data.get(field) is not None:
            setattr(pond, field, data[field])
    status = data.get("status")
    if status == "active":
        # Editar un estanque activo no borra el estado que dejo su ultima lectura.
        if pond.status == "inactive":
            pond.status = "normal"
    elif status is not None:
        pond.status = status
    pond.updated_at = clock.utc_now()
    db.flush()
    return pond


def delete_pond(db: Session, pond: Pond) -> None:
    """Borra el estanque con todo lo que cuelga de el, sin cargarlo en memoria."""
    pond_id = pond.pond_id
    alerts = select(Alert.alert_id).where(Alert.pond_id == pond_id)
    db.execute(
        delete(Recommendation).where(Recommendation.alert_id.in_(alerts)),
        execution_options={"synchronize_session": False},
    )
    for model in (Alert, Measurement, PondAssignment, PondSettings, Device, Pond):
        db.execute(delete(model).where(model.pond_id == pond_id), execution_options={"synchronize_session": False})
    db.expunge(pond)
