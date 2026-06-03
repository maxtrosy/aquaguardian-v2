from datetime import datetime
from typing import Any, Dict, List, Optional

from app.services import demo_store


def list_alerts(user_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    store = demo_store.get_user_store(user_id)
    alerts = list(reversed(store["alerts"]))
    return alerts[:limit] if limit else alerts


def list_alerts_by_pond(user_id: str, pond_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    store = demo_store.get_user_store(user_id)
    alerts = [alert for alert in reversed(store["alerts"]) if alert["pond_id"] == pond_id]
    return alerts[:limit] if limit else alerts


def create_alert(user_id: str, pond_id: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
    store = demo_store.get_user_store(user_id)
    timestamp = datetime.utcnow().isoformat()
    alert = {
        "id": "alert-{0:03d}".format(len(store["alerts"]) + 1),
        "pond_id": pond_id,
        "title": "Anomalia detectada",
        "message": ", ".join(analysis["messages"]),
        "severity": analysis["severity"],
        "status": "active",
        "resolved": False,
        "created_at": timestamp,
        "timestamp": timestamp,
        "recommendations": analysis["recommendations"],
        "anomaly_score": analysis["anomaly_score"],
        "score": analysis["score"],
    }
    store["alerts"].append(alert)
    return alert


def resolve_alert(user_id: str, alert_id: str) -> Optional[Dict[str, Any]]:
    store = demo_store.get_user_store(user_id)
    for alert in store["alerts"]:
        if alert["id"] == alert_id:
            alert["resolved"] = True
            alert["status"] = "resolved"
            return alert
    return None
