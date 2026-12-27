"""Correos de alerta: a quien, cuando, y que un fallo del correo no pierda la lectura."""

import pytest

from app.core import rate_limit
from app.services import email_service
from tests.dbkit import CRITICAL, NORMAL, reading


@pytest.fixture
def mail(monkeypatch):
    sent = []
    monkeypatch.setattr(email_service, "send_alert_email", lambda *args: sent.append(args))
    return sent


def turn_on(api):
    payload = {"notifications": {"emailNotifications": True}}
    assert api.put("/settings", "duena", json=payload).status_code == 200


def test_owner_gets_the_email_when_somebody_else_sends_the_reading(api, mail):
    turn_on(api)
    api.post("/measurements", "tecnico", json=reading("norte", CRITICAL))
    (email, name, pond_name, alert), = mail
    assert (email, name, pond_name) == ("duena@example.com", "Duena", "Norte")
    assert alert["severity"] == "high"


def test_no_email_unless_it_was_turned_on(api, mail):
    api.post("/measurements", "duena", json=reading("norte", CRITICAL))
    assert mail == []


def test_same_problem_is_notified_once_and_again_only_if_it_gets_worse(api, mail):
    turn_on(api)
    for ph in (6.4, 6.4, 6.3):
        api.post("/measurements", "duena", json=reading("norte", ph=ph))
    assert len(mail) == 1
    api.post("/measurements", "duena", json=reading("norte", CRITICAL))
    assert [alert["severity"] for *_, alert in mail] == ["low", "high"]


def test_emails_per_pond_have_a_limit(api, mail):
    turn_on(api)
    for _ in range(rate_limit.alert_emails_by_pond.limit + 3):
        alert = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()["alert"]
        api.patch(f"/alerts/{alert['id']}/resolve", "duena")
    assert len(mail) == rate_limit.alert_emails_by_pond.limit


def test_failed_email_does_not_lose_the_reading(api, monkeypatch):
    def fail(*_):
        raise RuntimeError("sin correo")

    monkeypatch.setattr(email_service, "send_alert_email", fail)
    turn_on(api)
    assert api.post("/measurements", "duena", json=reading("norte", CRITICAL)).status_code == 200
    assert len(api.get("/history/norte", "duena").json()) == 1


def test_closed_owner_account_gets_no_email(api, mail):
    turn_on(api)
    api.post("/admin/users/duena/deactivate", "admin")
    api.post("/measurements", "tecnico", json=reading("norte", CRITICAL))
    assert mail == []


def test_email_says_what_happened_and_how_to_stop_it(monkeypatch):
    sent = []
    monkeypatch.setattr(email_service, "_send_or_log", lambda *args: sent.append(args))
    alert = {"title": "pH bajo", "message": "pH en 5.7 (mínimo 6.5).", "recommendations": ["Medir otra vez."]}
    email_service.send_alert_email("ana@example.com", "Ana", "Norte", alert)
    (_, to, subject, body), = sent
    assert (to, subject) == ("ana@example.com", "Alerta en Norte: pH bajo")
    for text in ("pH en 5.7 (mínimo 6.5).", "- Medir otra vez.", "Notificaciones"):
        assert text in body


def test_links_are_never_logged_outside_a_local_machine(monkeypatch):
    monkeypatch.setattr(email_service.settings, "email_provider", "")
    monkeypatch.setattr(email_service.settings, "environment", "staging")
    with pytest.raises(RuntimeError):
        email_service.send_password_reset_email("ana@example.com", "Ana", "https://example.com/?token=secreto")


# ── Sensores que reportan ────────────────────────────────────────────────────

def test_reporting_sensor_comes_back_online(api, monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "device_offline_after_minutes", -1)
    assert api.get("/edge/devices/sensor-1", "duena").json()["is_online"] is False
    monkeypatch.setattr(settings, "device_offline_after_minutes", 120)
    payload = reading("norte", NORMAL, device_id="sensor-1", battery_percent=41)
    before = api.get("/edge/devices/sensor-1", "duena").json()["last_seen"]
    assert api.post("/measurements", "duena", json=payload).status_code == 200
    device = api.get("/edge/devices/sensor-1", "duena").json()
    assert (device["battery"], device["is_online"]) == (41, True)
    assert device["last_seen"] > before


def test_sensor_of_another_pond_cannot_sign_the_reading(api):
    payload = reading("sur", device_id="sensor-1")
    assert api.post("/measurements", "duena", json=payload).status_code == 422
    assert api.get("/history/sur", "duena").json() == []
