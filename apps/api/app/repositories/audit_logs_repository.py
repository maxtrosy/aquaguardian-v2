from typing import Any, Dict, List, Optional
import json

from sqlalchemy.orm import Session

from app.core import clock
from app.models.audit_log import AuditLog


def audit_to_dict(row: AuditLog) -> Dict[str, Any]:
    return {
        "id": row.id,
        "actor_user_id": row.actor_user_id,
        "action": row.action,
        "target_type": row.target_type,
        "target_id": row.target_id,
        "metadata": json.loads(row.metadata_json) if row.metadata_json else {},
        "created_at": clock.iso(row.created_at),
    }


def create_audit_log(
    db: Session,
    actor_user_id: Optional[str],
    action: str,
    target_type: str,
    target_id: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    row = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata_json=json.dumps(metadata or {}),
        created_at=clock.utc_now(),
    )
    db.add(row)
    db.flush()
    return row


def list_audit_logs(db: Session, limit: int = 100) -> List[Dict[str, Any]]:
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
    return [audit_to_dict(row) for row in rows]
