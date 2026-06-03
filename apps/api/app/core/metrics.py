"""
metrics.py
----------
Lightweight in-memory request metrics for the AquaGuardian API.
Resets on every restart (intentional for MVP).
Thread-safe via threading.Lock.
"""

import threading
from datetime import datetime
from typing import Any, Dict


class _Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at: str = datetime.utcnow().isoformat()
        self._total: int = 0
        self._by_status: Dict[str, int] = {"2xx": 0, "4xx": 0, "5xx": 0}
        self._last_request_at: str = ""

    def record(self, status_code: int) -> None:
        with self._lock:
            self._total += 1
            self._last_request_at = datetime.utcnow().isoformat()
            if 200 <= status_code < 300:
                self._by_status["2xx"] += 1
            elif 400 <= status_code < 500:
                self._by_status["4xx"] += 1
            elif 500 <= status_code < 600:
                self._by_status["5xx"] += 1

    def snapshot(self) -> Dict[str, Any]:
        now = datetime.utcnow()
        started = datetime.fromisoformat(self._started_at)
        uptime = int((now - started).total_seconds())
        with self._lock:
            return {
                "uptime_seconds": uptime,
                "requests_total": self._total,
                "requests_by_status": dict(self._by_status),
                "last_request_at": self._last_request_at or None,
                "started_at": self._started_at,
            }


metrics = _Metrics()
