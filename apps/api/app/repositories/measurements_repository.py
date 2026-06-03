from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.measurement import Measurement
from app.repositories.ponds_repository import get_pond_by_id


def measurement_to_dict(row: Measurement) -> Dict[str, Any]:
    timestamp = row.timestamp.isoformat() if row.timestamp else None
    created_at = row.created_at.isoformat() if row.created_at else timestamp
    return {
        "id": "{0}-{1}".format(row.pond_id, row.id),
        "pond_id": row.pond_id,
        "timestamp": timestamp,
        "created_at": created_at,
        "temperature": row.temperature,
        "ph": row.ph,
        "oxygen": row.oxygen,
        "dissolved_oxygen": row.dissolved_oxygen,
        "turbidity": row.turbidity,
        "nitrite": row.nitrite,
        "ammonia": row.ammonia,
        "score": row.score,
        "anomaly_score": row.anomaly_score,
        "risk_score": row.score,
        "risk_value": row.score,
        "risk_confidence": 0.92,
        "threshold": row.threshold,
        "is_anomaly": row.is_anomaly,
        "severity": row.severity,
        "status": row.status,
        "system_state": row.status,
        "risk_level": row.severity,
        "alert_level": row.severity,
        "alert_reason": "Análisis registrado",
        "recommendations": [],
        "recommendation_priority": "high" if row.severity == "high" else row.severity,
        "model_version": row.model_version,
        "engine": getattr(row, "engine", "rules-fallback"),
    }


def list_history(db: Session, user_id: str, pond_id: str, limit: Optional[int] = None, is_admin: bool = False) -> List[Dict[str, Any]]:
    if not get_pond_by_id(db, user_id, pond_id, is_admin=is_admin):
        return []
    query = db.query(Measurement).filter(Measurement.pond_id == pond_id).order_by(Measurement.timestamp.asc())
    rows = query.all()
    if limit:
        rows = rows[-limit:]
    return [measurement_to_dict(row) for row in rows]


def latest_measurement(db: Session, user_id: str, pond_id: str, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    if not get_pond_by_id(db, user_id, pond_id, is_admin=is_admin):
        return None
    row = (
        db.query(Measurement)
        .filter(Measurement.pond_id == pond_id)
        .order_by(Measurement.timestamp.desc())
        .first()
    )
    return measurement_to_dict(row) if row else None


def create_measurement(db: Session, user_id: str, pond_id: str, payload: Any, analysis: Dict[str, Any]) -> Dict[str, Any]:
    oxygen = payload.oxygen if payload.oxygen is not None else payload.dissolved_oxygen
    now = datetime.utcnow()
    row = Measurement(
        pond_id=pond_id,
        timestamp=now,
        temperature=payload.temperature,
        ph=payload.ph,
        oxygen=oxygen,
        dissolved_oxygen=oxygen,
        turbidity=payload.turbidity,
        nitrite=payload.nitrite or 0.0,
        ammonia=payload.ammonia or 0.0,
        score=analysis["score"],
        anomaly_score=analysis["anomaly_score"],
        threshold=analysis["threshold"],
        is_anomaly=analysis["is_anomaly"],
        severity=analysis["severity"],
        status=analysis["status"],
        model_version=analysis["model_version"],
        engine=analysis.get("engine", "rules-fallback"),
        created_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return measurement_to_dict(row)
