from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment


def pond_to_dict(pond: Pond) -> Dict[str, Any]:
    timestamp = pond.last_update.isoformat() if pond.last_update else None
    return {
        "id": pond.pond_id,
        "pond_id": pond.pond_id,
        "name": pond.name,
        "location": pond.location,
        "status": pond.status,
        "system_state": pond.status,
        "operational_status": "active",
        "last_update": timestamp,
        "last_measurement": timestamp,
    }


def list_all_ponds(db: Session) -> List[Dict[str, Any]]:
    """Admin-only: list all ponds regardless of owner."""
    rows = db.query(Pond).order_by(Pond.pond_id.asc()).all()
    return [pond_to_dict(row) for row in rows]


def list_ponds_by_user(db: Session, user_id: str) -> List[Dict[str, Any]]:
    assigned = db.query(PondAssignment.pond_id).filter(PondAssignment.user_id == user_id)
    rows = (
        db.query(Pond)
        .filter(or_(Pond.user_id == user_id, Pond.pond_id.in_(assigned)))
        .order_by(Pond.pond_id.asc())
        .all()
    )
    return [pond_to_dict(row) for row in rows]


def list_owned_ponds(db: Session, user_id: str) -> List[Dict[str, Any]]:
    rows = db.query(Pond).filter(Pond.user_id == user_id).order_by(Pond.pond_id.asc()).all()
    return [pond_to_dict(row) for row in rows]


def get_pond_by_id(db: Session, user_id: str, pond_id: str, is_admin: bool = False) -> Optional[Pond]:
    if is_admin:
        return db.query(Pond).filter(Pond.pond_id == pond_id).first()
    assigned = db.query(PondAssignment.pond_id).filter(PondAssignment.user_id == user_id)
    return (
        db.query(Pond)
        .filter(Pond.pond_id == pond_id, or_(Pond.user_id == user_id, Pond.pond_id.in_(assigned)))
        .first()
    )


def create_pond(db: Session, user_id: str, payload: Any) -> Dict[str, Any]:
    now = datetime.utcnow()
    pond = Pond(
        pond_id=payload.pond_id,
        user_id=user_id,
        name=payload.name or payload.pond_id,
        location=payload.location or "Demo Farm",
        status="normal" if payload.status in (None, "active") else payload.status,
        last_update=now,
        created_at=now,
        updated_at=now,
    )
    db.add(pond)
    db.commit()
    db.refresh(pond)
    return pond_to_dict(pond)


def update_pond_status(db: Session, user_id: str, pond_id: str, status: str, last_update: datetime, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    pond = get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
    if not pond:
        return None
    pond.status = status
    pond.last_update = last_update
    pond.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(pond)
    return pond_to_dict(pond)


def update_pond(db: Session, user_id: str, pond_id: str, payload: Any, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    pond = get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
    if not pond:
        return None
    data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
    for field in ("name", "location", "status"):
        value = data.get(field)
        if value is not None:
            setattr(pond, field, "normal" if field == "status" and value == "active" else value)
    pond.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(pond)
    return pond_to_dict(pond)


def delete_pond(db: Session, user_id: str, pond_id: str, is_admin: bool = False) -> bool:
    pond = get_pond_by_id(db, user_id, pond_id, is_admin=is_admin)
    if not pond:
        return False
    db.delete(pond)
    db.commit()
    return True
