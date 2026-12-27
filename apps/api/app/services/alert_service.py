"""Alertas en memoria. Mismas reglas que alerts_repository."""

from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple
import uuid

from app.core import clock
from app.services import demo_store
from app.services.anomaly_service import FALSE_ALARM, alert_text, describe_causes, join_flags, severity_rank, split_flags


def list_alerts(
    pond_ids: Iterable[str],
    severity: Optional[str] = None,
    resolved: Optional[bool] = None,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    visible = set(pond_ids)
    rows = [
        alert
        for data in demo_store.USER_DATA.values()
        for alert in data["alerts"]
        if alert["pond_id"] in visible
        and (not severity or alert["severity"] == severity)
        and (resolved is None or alert["resolved"] == resolved)
    ]
    rows.sort(key=lambda alert: alert["timestamp"], reverse=True)
    return rows[:limit] if limit else rows


def list_reviews(pond_id: str, since: datetime) -> List[Tuple[datetime, Tuple[str, ...], bool]]:
    rows = [(clock.parse(alert["resolved_at"]), alert) for alert in list_alerts([pond_id], resolved=True)]
    return [
        (when, split_flags(alert.get("flags")), alert["outcome"] == FALSE_ALARM) for when, alert in rows if when >= since
    ]


def raise_alert(
    owner_id: str, pond_id: str, analysis: Dict[str, Any], moment: datetime, is_recent: bool
) -> Tuple[Dict[str, Any], bool]:
    when = clock.iso(moment)
    pending = list_alerts([pond_id], resolved=False, limit=1)
    current = severity_rank(analysis["severity"])
    if pending:
        alert = pending[0]
    else:
        alert = {
            "id": "{0}-alert-{1}".format(pond_id, uuid.uuid4().hex[:12]),
            "pond_id": pond_id, "status": "active", "resolved": False,
            "resolved_at": None, "resolved_by": None, "outcome": None, "occurrences": 0,
            "created_at": when, "timestamp": when, "severity": None,
        }
        demo_store.get_user_store(owner_id)["alerts"].append(alert)
    alert["created_at"] = clock.iso(min(clock.parse(alert["created_at"]), moment))
    alert["timestamp"] = clock.iso(max(clock.parse(alert["timestamp"]), moment))
    alert["occurrences"] += 1
    alert["flags"] = join_flags(alert.get("flags"), analysis["flags"])
    alert["causes"] = describe_causes(alert["flags"])
    if current >= severity_rank(alert["severity"]):
        alert["title"], alert["message"] = alert_text(analysis)
        alert["severity"] = analysis["severity"]
        alert["recommendations"] = analysis["recommendations"]
        alert["anomaly_score"] = alert["score"] = analysis["anomaly_score"]
    notify = is_recent and current > severity_rank(alert.get("notified_severity"))
    if notify:
        alert["notified_severity"] = analysis["severity"]
    return alert, notify


def resolve(alert: Dict[str, Any], user_id: str, outcome: Optional[str] = None) -> Dict[str, Any]:
    if outcome:
        alert["outcome"] = outcome
    if not alert["resolved"]:
        alert.update(resolved=True, status="resolved", resolved_at=clock.iso(clock.utc_now()), resolved_by=user_id)
    return alert
