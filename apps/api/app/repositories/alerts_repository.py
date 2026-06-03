from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.recommendation import Recommendation


def alert_to_dict(row: Alert) -> Dict[str, Any]:
    recommendations = [item.text for item in row.recommendations]
    created_at = row.created_at.isoformat() if row.created_at else None
    timestamp = row.timestamp.isoformat() if row.timestamp else created_at
    return {
        "id": row.alert_id,
        "pond_id": row.pond_id,
        "title": row.title,
        "message": row.message,
        "severity": row.severity,
        "status": row.status,
        "resolved": row.resolved,
        "created_at": created_at,
        "timestamp": timestamp,
        "recommendations": recommendations,
    }


def list_alerts_by_user(db: Session, user_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    query = db.query(Alert).filter(Alert.user_id == user_id).order_by(Alert.timestamp.desc())
    rows = query.limit(limit).all() if limit else query.all()
    return [alert_to_dict(row) for row in rows]


def list_alerts_by_pond(db: Session, user_id: str, pond_id: str, limit: Optional[int] = None, is_admin: bool = False) -> List[Dict[str, Any]]:
    if is_admin:
        query = db.query(Alert).filter(Alert.pond_id == pond_id).order_by(Alert.timestamp.desc())
    else:
        query = db.query(Alert).filter(Alert.user_id == user_id, Alert.pond_id == pond_id).order_by(Alert.timestamp.desc())
    rows = query.limit(limit).all() if limit else query.all()
    return [alert_to_dict(row) for row in rows]


def create_alert(db: Session, user_id: str, pond_id: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
    now = datetime.utcnow()
    count = db.query(Alert).filter(Alert.user_id == user_id).count() + 1
    alert_id = "{0}-alert-{1:03d}".format(user_id, count)
    row = Alert(
        alert_id=alert_id,
        user_id=user_id,
        pond_id=pond_id,
        title="Anomalia detectada",
        message=", ".join(analysis["messages"]),
        severity=analysis["severity"],
        status="active",
        resolved=False,
        created_at=now,
        timestamp=now,
    )
    db.add(row)
    db.flush()
    for text in analysis.get("recommendations", []):
        db.add(Recommendation(alert_id=alert_id, text=text, priority=analysis["severity"], created_at=now))
    db.commit()
    db.refresh(row)
    return alert_to_dict(row)


def resolve_alert(db: Session, user_id: str, alert_id: str) -> Optional[Dict[str, Any]]:
    row = db.query(Alert).filter(Alert.user_id == user_id, Alert.alert_id == alert_id).first()
    if not row:
        return None
    row.resolved = True
    row.status = "resolved"
    db.commit()
    db.refresh(row)
    return alert_to_dict(row)
