from datetime import datetime
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment


def has_assignment(db: Session, user_id: str, pond_id: str) -> bool:
    """Return True if the user has an explicit assignment to the pond."""
    return (
        db.query(PondAssignment)
        .filter(PondAssignment.user_id == user_id, PondAssignment.pond_id == pond_id)
        .first()
    ) is not None


def list_assigned_ponds(db: Session, user_id: str) -> List[str]:
    """Return list of pond_ids assigned to a user (cross-owner access)."""
    rows = db.query(PondAssignment.pond_id).filter(PondAssignment.user_id == user_id).all()
    return [r.pond_id for r in rows]


def assignment_to_dict(row: PondAssignment, pond_name: str = None) -> Dict:
    return {
        "id": row.id,
        "user_id": row.user_id,
        "pond_id": row.pond_id,
        "pond_name": pond_name,
        "role": row.role,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def list_assignments_by_user(db: Session, user_id: str) -> List[Dict]:
    rows = (
        db.query(PondAssignment, Pond.name)
        .outerjoin(Pond, Pond.pond_id == PondAssignment.pond_id)
        .filter(PondAssignment.user_id == user_id)
        .order_by(PondAssignment.pond_id.asc())
        .all()
    )
    return [assignment_to_dict(row, pond_name) for row, pond_name in rows]


def create_assignment(db: Session, user_id: str, pond_id: str, role: str = "technician", created_by: str = None) -> PondAssignment:
    existing = (
        db.query(PondAssignment)
        .filter(PondAssignment.user_id == user_id, PondAssignment.pond_id == pond_id)
        .first()
    )
    if existing:
        existing.role = role
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing
    now = datetime.utcnow()
    row = PondAssignment(user_id=user_id, pond_id=pond_id, role=role, created_by=created_by, created_at=now, updated_at=now)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def delete_assignment(db: Session, user_id: str, pond_id: str) -> bool:
    row = (
        db.query(PondAssignment)
        .filter(PondAssignment.user_id == user_id, PondAssignment.pond_id == pond_id)
        .first()
    )
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True
