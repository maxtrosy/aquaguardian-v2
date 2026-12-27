from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.core import clock
from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment


def _find(db: Session, user_id: str, pond_id: str) -> Optional[PondAssignment]:
    return (
        db.query(PondAssignment)
        .filter(PondAssignment.user_id == user_id, PondAssignment.pond_id == pond_id)
        .first()
    )


def has_assignment(db: Session, user_id: str, pond_id: str) -> bool:
    """Return True if the user has an explicit assignment to the pond."""
    return _find(db, user_id, pond_id) is not None


def assignment_to_dict(row: PondAssignment, pond_name: str = None) -> Dict:
    return {
        "id": row.id,
        "user_id": row.user_id,
        "pond_id": row.pond_id,
        "pond_name": pond_name,
        "role": row.role,
        "created_by": row.created_by,
        "created_at": clock.iso(row.created_at),
    }


def list_assignments(db: Session, user_id: Optional[str] = None) -> List[Dict]:
    """Asignaciones de una persona, o las de todas si no se indica ninguna."""
    query = db.query(PondAssignment, Pond.name).join(Pond, Pond.pond_id == PondAssignment.pond_id)
    if user_id is not None:
        query = query.filter(PondAssignment.user_id == user_id)
    return [assignment_to_dict(row, name) for row, name in query.order_by(PondAssignment.pond_id.asc())]


def save_assignment(db: Session, user_id: str, pond_id: str, role: str, created_by: str = None) -> PondAssignment:
    now = clock.utc_now()
    row = _find(db, user_id, pond_id)
    if row is None:
        row = PondAssignment(user_id=user_id, pond_id=pond_id, created_by=created_by, created_at=now)
        db.add(row)
    row.role = role
    row.updated_at = now
    db.flush()
    return row


def delete_assignment(db: Session, user_id: str, pond_id: str) -> bool:
    row = _find(db, user_id, pond_id)
    if row is None:
        return False
    db.delete(row)
    db.flush()
    return True
