from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.ml.features import VARIABLES
from app.models.measurement import Measurement
from app.models.pond import Pond
from app.repositories.ponds_repository import accessible_pond_ids
from app.services.anomaly_service import explain_stored


MAX_HISTORY = 1000
# Tres dias de un sensor que mide cada minuto.
MAX_RECENT = 5000


def measurement_to_dict(row: Measurement) -> Dict[str, Any]:
    timestamp = clock.iso(row.timestamp)
    messages, recommendations = explain_stored(row.flags, row.is_anomaly, {
        "temperature": row.temperature, "ph": row.ph, "oxygen": row.oxygen,
        "turbidity": row.turbidity, "nitrite": row.nitrite, "ammonia": row.ammonia,
    })
    return {
        "id": "{0}-{1}".format(row.pond_id, row.id),
        "pond_id": row.pond_id,
        "device_id": row.device_id,
        "timestamp": timestamp,
        "created_at": clock.iso(row.created_at) or timestamp,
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
        # Ningun motor calcula una confianza: antes salia un 0.92 fijo.
        "risk_confidence": None,
        "threshold": row.threshold,
        "is_anomaly": row.is_anomaly,
        "severity": row.severity,
        "status": row.status,
        "system_state": row.status,
        "risk_level": row.severity,
        "alert_level": row.severity,
        "alert_reason": ", ".join(messages),
        "recommendations": recommendations,
        "recommendation_priority": row.severity,
        "model_version": row.model_version,
        "engine": row.engine,
    }


def list_history(db: Session, pond_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """Las ultimas `limit` lecturas, de la mas vieja a la mas nueva."""
    rows = (
        db.query(Measurement)
        .filter(Measurement.pond_id == pond_id)
        .order_by(Measurement.timestamp.desc(), Measurement.id.desc())
        .limit(min(limit or MAX_HISTORY, MAX_HISTORY))
        .all()
    )
    return [measurement_to_dict(row) for row in reversed(rows)]


def recent_values(
    db: Session, pond_id: str, since: datetime, limit: Optional[int] = MAX_RECENT
) -> List[Tuple[datetime, Tuple[Optional[float], ...]]]:
    """(fecha, valores) de las lecturas desde `since`, de la mas vieja a la mas nueva."""
    rows = (
        db.query(Measurement.timestamp, *(getattr(Measurement, name) for name in VARIABLES))
        .filter(Measurement.pond_id == pond_id, Measurement.timestamp >= since)
        .order_by(Measurement.timestamp.desc(), Measurement.id.desc())
        .limit(limit)
        .all()
    )
    return [(row[0], tuple(row[1:])) for row in reversed(rows)]


def ponds_with_latest(
    db: Session, user_id: str, is_admin: bool = False, pond_id: Optional[str] = None
) -> List[Tuple[Pond, Optional[Measurement]]]:
    """Cada estanque visible con su ultima lectura, en una sola consulta."""
    latest = (
        select(Measurement.id)
        .where(Measurement.pond_id == Pond.pond_id)
        .order_by(Measurement.timestamp.desc(), Measurement.id.desc())
        .limit(1)
        .correlate(Pond)
        .scalar_subquery()
    )
    query = (
        db.query(Pond, Measurement)
        .outerjoin(Measurement, Measurement.id == latest)
        .filter(Pond.pond_id.in_(accessible_pond_ids(user_id, is_admin)))
    )
    if pond_id is not None:
        query = query.filter(Pond.pond_id == pond_id)
    return [(pond, measurement) for pond, measurement in query.order_by(Pond.pond_id.asc())]


def saved_moments(db: Session, device_id: str, moments: Sequence[datetime]) -> Set[datetime]:
    """Cuales de estas lecturas del sensor ya estan guardadas."""
    query = db.query(Measurement.timestamp).filter(
        Measurement.device_id == device_id, Measurement.timestamp.in_(moments)
    )
    return {moment for (moment,) in query}


def create_measurement(
    db: Session, data: Dict[str, Any], analysis: Dict[str, Any], moment: datetime, device_id: Optional[str] = None
) -> Measurement:
    row = Measurement(
        **data,
        device_id=device_id,
        timestamp=moment,
        created_at=clock.utc_now(),
        score=analysis["score"],
        anomaly_score=analysis["anomaly_score"],
        threshold=analysis["threshold"],
        is_anomaly=analysis["is_anomaly"],
        severity=analysis["severity"],
        status=analysis["status"],
        model_version=analysis["model_version"],
        engine=analysis["engine"],
        flags=",".join(analysis["flags"]),
    )
    db.add(row)
    db.flush()
    return row
