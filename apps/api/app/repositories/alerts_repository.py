from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session, selectinload

from app.core import clock
from app.models.alert import Alert
from app.models.recommendation import Recommendation
from app.repositories.ponds_repository import accessible_pond_ids
from app.services.anomaly_service import FALSE_ALARM, alert_text, describe_causes, join_flags, severity_rank, split_flags


def alert_to_dict(row: Alert) -> Dict[str, Any]:
    created_at = clock.iso(row.created_at)
    return {
        "id": row.alert_id,
        "pond_id": row.pond_id,
        "title": row.title,
        "message": row.message,
        "severity": row.severity,
        "status": row.status,
        "resolved": row.resolved,
        "resolved_at": clock.iso(row.resolved_at),
        "resolved_by": row.resolved_by,
        "outcome": row.outcome,
        "occurrences": row.occurrences,
        "created_at": created_at,
        "timestamp": clock.iso(row.timestamp) or created_at,
        "recommendations": [item.text for item in row.recommendations],
        "causes": describe_causes(row.flags),
        "anomaly_score": row.anomaly_score,
        "score": row.anomaly_score,
    }


def _visible(db: Session, user_id: str, is_admin: bool):
    return db.query(Alert).filter(Alert.pond_id.in_(accessible_pond_ids(user_id, is_admin)))


def list_alerts(
    db: Session,
    user_id: str,
    is_admin: bool = False,
    pond_id: Optional[str] = None,
    severity: Optional[str] = None,
    resolved: Optional[bool] = None,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    query = _visible(db, user_id, is_admin).options(selectinload(Alert.recommendations))
    if pond_id:
        query = query.filter(Alert.pond_id == pond_id)
    if severity:
        query = query.filter(Alert.severity == severity)
    if resolved is not None:
        query = query.filter(Alert.resolved.is_(resolved))
    query = query.order_by(Alert.timestamp.desc(), Alert.id.desc())
    return [alert_to_dict(row) for row in (query.limit(limit) if limit else query)]


def get_alert(db: Session, user_id: str, alert_id: str, is_admin: bool = False) -> Optional[Alert]:
    return _visible(db, user_id, is_admin).filter(Alert.alert_id == alert_id).first()


def list_reviews(db: Session, pond_id: str, since: datetime) -> List[Tuple[datetime, Tuple[str, ...], bool]]:
    """(cuando se cerro, codigos, si fue falsa) de las alertas del estanque que alguien cerro."""
    rows = db.query(Alert.resolved_at, Alert.flags, Alert.outcome).filter(
        Alert.pond_id == pond_id, Alert.resolved.is_(True), Alert.resolved_at >= since
    )
    return [(when, split_flags(flags), outcome == FALSE_ALARM) for when, flags, outcome in rows]


def raise_alert(
    db: Session, owner_id: str, pond_id: str, analysis: Dict[str, Any], moment: datetime, is_recent: bool
) -> Tuple[Alert, bool]:
    """Abre una alerta, o actualiza la que el estanque ya tenga pendiente.

    Un sensor que reporta cada pocos minutos crearia decenas de alertas por el
    mismo problema. Devuelve tambien si hay que avisar: la lectura es de ahora y es
    peor que lo que ya se aviso.
    """
    row = (
        db.query(Alert)
        .filter(Alert.pond_id == pond_id, Alert.resolved.is_(False))
        .order_by(Alert.timestamp.desc(), Alert.id.desc())
        .first()
    )
    current = severity_rank(analysis["severity"])
    if row is None:
        row = Alert(
            alert_id="{0}-alert-{1}".format(pond_id, uuid.uuid4().hex[:12]),
            user_id=owner_id, pond_id=pond_id, status="active", resolved=False,
            occurrences=0, created_at=moment, timestamp=moment,
        )
        db.add(row)
    # Una lectura atrasada puede ser anterior a todo lo que ya tenia la alerta.
    row.created_at, row.timestamp = min(row.created_at, moment), max(row.timestamp, moment)
    row.occurrences += 1
    row.flags = join_flags(row.flags, analysis["flags"])
    if current >= severity_rank(row.severity):
        row.title, row.message = alert_text(analysis)
        row.severity = analysis["severity"]
        row.anomaly_score = analysis["anomaly_score"]
        texts = analysis["recommendations"]
        if [item.text for item in row.recommendations] != texts:
            row.recommendations = [
                Recommendation(text=text, priority=analysis["severity"], created_at=moment) for text in texts
            ]
    notify = is_recent and current > severity_rank(row.notified_severity)
    if notify:
        row.notified_severity = analysis["severity"]
    db.flush()
    return row, notify


def resolve(db: Session, row: Alert, user_id: str, outcome: Optional[str] = None) -> Alert:
    if outcome:
        row.outcome = outcome
    if not row.resolved:
        row.resolved = True
        row.status = "resolved"
        row.resolved_at = clock.utc_now()
        row.resolved_by = user_id
    db.flush()
    return row
