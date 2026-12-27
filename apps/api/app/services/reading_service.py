"""Guarda lecturas con su analisis y, si algo anda mal, su alerta.

Pueden venir de una persona o de un sensor, de a una o en lote, y llegar tarde o
repetidas. Las reglas son las mismas en la base y en memoria: lo que cambia es el
almacen (`DatabaseStore` o `MemoryStore`).
"""

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from sqlalchemy.orm import Session

from app.core import clock, rate_limit
from app.ml.features import VARIABLES
from app.models.device import Device
from app.models.pond import Pond
from app.repositories import (
    alerts_repository, devices_repository, measurements_repository, ponds_repository, users_repository,
)
from app.schemas.measurement import _Reading
from app.services import alert_service, demo_store, email_service, forecast_service, pond_service, settings_service
from app.services.anomaly_service import analyze_measurement

# Un correo sobre algo que paso hace horas asusta y ya no ayuda.
NOTIFY_WITHIN = timedelta(minutes=30)
# Para saber si la lectura anterior tampoco traia un parametro.
LOOK_BACK = timedelta(hours=2)
# Cuanto tiempo se tienen en cuenta las alertas que alguien reviso.
REVIEW_MEMORY = timedelta(days=90)
_TICK = timedelta(microseconds=1)

Values = Tuple[Optional[float], ...]


@dataclass(frozen=True)
class Review:
    """Una alerta que alguien cerro."""

    closed_at: datetime
    flags: Tuple[str, ...]
    was_false: bool


@dataclass(frozen=True)
class Owner:
    email: str
    name: str
    is_active: bool


class DatabaseStore:
    def __init__(self, db: Session, pond: Pond, device: Optional[Device] = None) -> None:
        self.db, self.pond, self.device = db, pond, device
        self.pond_id, self.pond_name = pond.pond_id, pond.name
        self.is_inactive = pond.status == "inactive"
        self.device_id = device.device_id if device else None

    def limits(self) -> Dict[str, Any]:
        return settings_service.effective_values(self.pond.user_id, self.pond_id, self.db)

    def owner(self) -> Optional[Owner]:
        user = users_repository.get_user_by_id(self.db, self.pond.user_id)
        return Owner(user.email, user.name, user.is_active) if user else None

    def history(self, since: datetime) -> List[Tuple[datetime, Values]]:
        return measurements_repository.recent_values(self.db, self.pond_id, since)

    def already_saved(self, moments: Sequence[datetime]) -> Set[datetime]:
        return measurements_repository.saved_moments(self.db, self.device_id, moments)

    def reviews(self, since: datetime) -> List[Review]:
        return [Review(*row) for row in alerts_repository.list_reviews(self.db, self.pond_id, since)]

    def add(self, data: Dict[str, Any], analysis: Dict[str, Any], moment: datetime) -> Dict[str, Any]:
        row = measurements_repository.create_measurement(self.db, data, analysis, moment, self.device_id)
        return measurements_repository.measurement_to_dict(row)

    def update_pond(self, status: str, moment: datetime) -> None:
        ponds_repository.record_reading(self.pond, self.pond.status if self.is_inactive else status, moment)

    def pond_status(self) -> str:
        return self.pond.status

    def raise_alert(self, analysis: Dict[str, Any], moment: datetime, is_recent: bool) -> Tuple[Dict[str, Any], bool]:
        row, notify = alerts_repository.raise_alert(
            self.db, self.pond.user_id, self.pond_id, analysis, moment, is_recent
        )
        return alerts_repository.alert_to_dict(row), notify

    def last_signal(self) -> Optional[datetime]:
        return self.device.last_seen

    def record_signal(self, moment: datetime, reading: _Reading) -> None:
        if self.last_signal() is None or moment >= self.device.last_seen:
            devices_repository.record_signal(
                self.device, moment, reading.battery_percent, reading.voltage, reading.signal_dbm
            )


class MemoryStore:
    def __init__(self, pond: Dict[str, Any], device: Optional[Dict[str, Any]] = None) -> None:
        self.pond, self.device = pond, device
        self.pond_id, self.pond_name = pond["pond_id"], pond["name"]
        self.is_inactive = pond["operational_status"] == "inactive"
        self.device_id = device["device_id"] if device else None
        self.owner_id = demo_store.owner_of(self.pond_id)

    def limits(self) -> Dict[str, Any]:
        return settings_service.effective_values(self.owner_id, self.pond_id)

    def owner(self) -> Optional[Owner]:
        user = demo_store.get_user_by_id(self.owner_id)
        return Owner(user["email"], user["name"], user.get("is_active", True)) if user else None

    def history(self, since: datetime) -> List[Tuple[datetime, Values]]:
        return pond_service.recent_values(self.owner_id, self.pond_id, since)

    def already_saved(self, moments: Sequence[datetime]) -> Set[datetime]:
        return pond_service.saved_moments(self.device_id) & set(moments)

    def reviews(self, since: datetime) -> List[Review]:
        return [Review(*row) for row in alert_service.list_reviews(self.pond_id, since)]

    def add(self, data: Dict[str, Any], analysis: Dict[str, Any], moment: datetime) -> Dict[str, Any]:
        return pond_service.record_measurement(self.owner_id, data, analysis, moment, self.device_id)

    def update_pond(self, status: str, moment: datetime) -> None:
        when = clock.iso(moment)
        self.pond.update(last_update=when, last_measurement=when)
        if not self.is_inactive:
            self.pond.update(status=status, system_state=status)

    def pond_status(self) -> str:
        return "inactive" if self.is_inactive else self.pond["status"]

    def raise_alert(self, analysis: Dict[str, Any], moment: datetime, is_recent: bool) -> Tuple[Dict[str, Any], bool]:
        return alert_service.raise_alert(self.owner_id, self.pond_id, analysis, moment, is_recent)

    def last_signal(self) -> Optional[datetime]:
        return clock.parse(self.device["last_seen"]) if self.device["last_seen"] else None

    def record_signal(self, moment: datetime, reading: _Reading) -> None:
        if self.last_signal() and moment < self.last_signal():
            return
        when = clock.iso(moment)
        self.device.update(status="online", is_online=True, last_seen=when, last_seen_at=when, last_sync_at=when)
        if reading.battery_percent is not None:
            self.device.update(battery=reading.battery_percent, battery_percent=reading.battery_percent)
        for field in ("voltage", "signal_dbm"):
            if getattr(reading, field) is not None:
                self.device[field] = getattr(reading, field)


@dataclass
class Outcome:
    """Lo que paso con un envio. `results` va en el orden en que llegaron; None es una repetida."""

    results: List[Optional[Dict[str, Any]]]
    to_notify: Optional[Dict[str, Any]] = None


def _tolerance(reviews: Sequence[Review]) -> Dict[str, float]:
    """Cuanto mas raro tiene que ser un valor para avisar, segun las falsas alarmas del estanque."""
    count = Counter(code for review in reviews if review.was_false for code in review.flags)
    return {code: min(forecast_service.FALSE_ALARM_STEP ** n, forecast_service.MAX_TOLERANCE)
            for code, n in count.items()}


def _moments(store, readings: Sequence[_Reading], now: datetime) -> List[datetime]:
    """La hora de cada lectura. Las que no la traen son de ahora, sin repetirse aunque lleguen juntas."""
    last = store.last_signal() if store.device_id else None
    untimed = last + _TICK if last and now <= last <= now + timedelta(seconds=1) else now
    moments = []
    for reading in readings:
        moments.append(reading.moment() or untimed)
        untimed += _TICK
    return moments


def save(store, readings: Sequence[_Reading]) -> Outcome:
    now = clock.utc_now()
    moments = _moments(store, readings, now)
    order = sorted(range(len(readings)), key=moments.__getitem__)
    first, last = moments[order[0]], moments[order[-1]]

    limits = store.limits()
    reviews = store.reviews(now - REVIEW_MEMORY)
    # Quien cerro la ultima alerta ya reviso el estanque hasta ese momento.
    reviewed_until = max((review.closed_at for review in reviews), default=None)
    tolerance = _tolerance(reviews)
    timed = [moment for moment, reading in zip(moments, readings) if reading.measured_at]
    saved = store.already_saved(timed) if store.device_id and timed else set()

    since = [forecast_service.history_start(store.pond_id, moment) for moment in {first, last}]
    history = store.history(min([first - LOOK_BACK, *(moment for moment in since if moment)]))
    times, rows = [moment for moment, _ in history], [values for _, values in history]

    outcome = Outcome(results=[None] * len(readings))
    for i in order:
        reading, moment = readings[i], moments[i]
        if moment in saved:
            continue
        if store.device_id:
            saved.add(moment)
        place = bisect_right(times, moment)
        values = reading.values()
        # Una falla suelta de una sonda es comun; dos seguidas ya no.
        previous = dict(zip(VARIABLES, rows[place - 1])) if place else {}
        failed = [name for name in reading.failed() if previous.get(name, 0) is None]

        start = forecast_service.history_start(store.pond_id, moment)
        forecast = None
        if start:
            begin = bisect_right(times, start)
            forecast = forecast_service.check(
                store.pond_id, values, moment, list(zip(times[begin:place], rows[begin:place])), tolerance
            )
        analysis = analyze_measurement(values, limits, forecast, failed)
        measurement = store.add({"pond_id": store.pond_id, **values}, analysis, moment)

        is_latest = place == len(times)
        times.insert(place, moment)
        rows.insert(place, tuple(values[name] for name in VARIABLES))
        if is_latest:
            store.update_pond(analysis["status"], moment)

        alert = None
        already_reviewed = reviewed_until is not None and moment < reviewed_until
        if analysis["is_anomaly"] and limits["auto_alerts"] and not store.is_inactive and not already_reviewed:
            alert, notify = store.raise_alert(analysis, moment, now - moment <= NOTIFY_WITHIN)
            if notify and limits["email_notifications"]:
                outcome.to_notify = alert
        outcome.results[i] = {"measurement": measurement, "analysis": analysis, "alert": alert}

    if store.device_id:
        store.record_signal(last, readings[order[-1]])
    return outcome


def notify_owner(notify: Optional[Callable], store, owner: Optional[Owner], alert: Dict[str, Any]) -> None:
    """Correo al dueno por una alerta nueva o que empeoro."""
    if notify and owner and owner.is_active and rate_limit.alert_emails_by_pond.allow(alert["pond_id"]):
        notify(
            email_service.deliver, email_service.send_alert_email, owner.email, owner.name, store.pond_name, alert
        )
