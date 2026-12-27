"""Estanques, lecturas, alertas y configuracion contra una base de datos."""

import pytest

from app.models.alert import Alert
from app.models.device import Device
from app.models.measurement import Measurement
from app.models.pond import Pond
from app.models.pond_assignment import PondAssignment
from app.models.recommendation import Recommendation
from app.models.settings import PondSettings
from tests.dbkit import CRITICAL, reading


# ── Quien ve y atiende las alertas ───────────────────────────────────────────

@pytest.mark.parametrize("sender", ["tecnico", "admin"])
def test_owner_sees_the_alert_when_somebody_else_sends_the_reading(api, sender):
    created = api.post("/measurements", sender, json=reading("norte", CRITICAL))
    assert created.status_code == 200, created.text
    for user in ("duena", "tecnico", "lector", "admin"):
        assert [a["pond_id"] for a in api.get("/alerts", user).json()] == ["norte"], user
    assert api.get("/alerts", "otra").json() == []


@pytest.mark.parametrize("user", ["duena", "tecnico", "admin"])
def test_anyone_with_write_access_resolves_the_alert(api, user):
    alert_id = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()["alert"]["id"]
    resolved = api.patch(f"/alerts/{alert_id}/resolve", user)
    assert resolved.status_code == 200
    assert resolved.json()["resolved"] is True
    assert resolved.json()["resolved_by"] == user
    assert resolved.json()["resolved_at"]


def test_strangers_and_readers_cannot_resolve(api):
    alert_id = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()["alert"]["id"]
    assert api.patch(f"/alerts/{alert_id}/resolve", "otra").status_code == 404
    assert api.patch(f"/alerts/{alert_id}/resolve", "lector").status_code == 403


def test_repeated_bad_readings_keep_one_open_alert(api):
    first = api.post("/measurements", "duena", json=reading("norte", ph=6.3)).json()["alert"]
    second = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()["alert"]
    third = api.post("/measurements", "duena", json=reading("norte", ph=6.3)).json()["alert"]
    assert first["id"] == second["id"] == third["id"]
    assert third["occurrences"] == 3
    assert third["severity"] == "high", "la alerta conserva lo peor que ocurrio hasta que alguien la atienda"
    assert third["created_at"] == first["created_at"]
    assert third["timestamp"] >= first["timestamp"]
    api.patch(f"/alerts/{first['id']}/resolve", "duena")
    fourth = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()["alert"]
    assert fourth["id"] != first["id"]


def test_alert_filters(api):
    api.post("/measurements", "duena", json=reading("norte", CRITICAL))
    low = api.post("/measurements", "duena", json=reading("sur", ph=6.4)).json()["alert"]
    api.patch(f"/alerts/{low['id']}/resolve", "duena")
    ponds = lambda **params: [a["pond_id"] for a in api.get("/alerts", "duena", params=params).json()]
    assert ponds(severity="high") == ["norte"]
    assert ponds(resolved="true") == ["sur"]
    assert ponds(pond_id="sur") == ["sur"]
    assert len(ponds(limit=1)) == 1


# ── Estanques ────────────────────────────────────────────────────────────────

def test_taken_pond_id_is_a_conflict_even_if_it_belongs_to_somebody_else(api):
    response = api.post("/ponds", "duena", json={"pond_id": "ajeno", "name": "Mio"})
    assert response.status_code == 409


@pytest.mark.parametrize("pond_id", ["__global__", "norte/2", "..", "a" * 65, "norte?x=1"])
def test_pond_id_must_be_usable_in_a_url(api, pond_id):
    assert api.post("/ponds", "duena", json={"pond_id": pond_id}).status_code == 422


def test_deleting_a_pond_removes_everything_that_hung_from_it(api):
    api.post("/measurements", "duena", json=reading("norte", CRITICAL))
    api.put("/settings/ponds/norte", "duena", json={"ph_max": 8})
    response = api.delete("/ponds/norte", "admin")
    assert response.status_code == 200, response.text
    for model in (Pond, Measurement, Alert, PondAssignment, PondSettings, Device):
        assert api.rows(model, pond_id="norte") == 0, model.__name__
    assert api.rows(Recommendation) == 0
    assert api.rows(Pond, pond_id="sur") == 1


def test_new_alerts_work_after_old_ones_are_gone(api):
    for pond in ("norte", "sur"):
        api.post("/measurements", "duena", json=reading(pond, CRITICAL))
    assert api.delete("/ponds/norte", "admin").status_code == 200
    api.post("/ponds", "duena", json={"pond_id": "nuevo"})
    assert api.post("/measurements", "duena", json=reading("nuevo", CRITICAL)).status_code == 200


def test_reader_assigned_to_a_pond_cannot_change_it(api):
    api.post("/admin/users/otra/pond-assignments", "admin", json={"pond_id": "norte", "role": "viewer"})
    assert api.get("/ponds/norte", "otra").status_code == 200
    assert api.put("/ponds/norte", "otra", json={"name": "Hackeado"}).status_code == 403
    assert api.post("/measurements", "otra", json=reading("norte")).status_code == 403
    assert api.put("/settings/ponds/norte", "otra", json={"ph_max": 8}).status_code == 403


# ── Lecturas ─────────────────────────────────────────────────────────────────

def test_reading_keeps_its_reason_and_its_advice(api):
    api.post("/measurements", "duena", json=reading("norte", oxygen=2.0))
    for body in (api.get("/status/norte", "duena").json(), api.get("/history/norte", "duena").json()[-1]):
        assert body["alert_reason"] == "Oxígeno disuelto bajo"
        assert any("aireadores" in text for text in body["recommendations"])


def test_no_invented_confidence(api):
    api.post("/measurements", "duena", json=reading("norte"))
    assert api.get("/status/norte", "duena").json()["risk_confidence"] is None


def test_reading_and_alert_are_saved_together_or_not_at_all(api, monkeypatch):
    from app.repositories import alerts_repository

    def boom(*_args, **_kwargs):
        raise RuntimeError("se cayo la base a mitad de camino")

    for name in ("create_alert", "raise_alert"):
        if hasattr(alerts_repository, name):
            monkeypatch.setattr(alerts_repository, name, boom)
    assert api.post("/measurements", "duena", json=reading("norte", CRITICAL)).status_code == 500
    assert api.rows(Measurement, pond_id="norte") == 0
    assert api.get("/ponds/norte", "duena").json()["status"] == "normal"


@pytest.mark.parametrize("field", ["oxygen", "turbidity", "ammonia", "nitrite", "ph", "temperature"])
@pytest.mark.parametrize("value", ["NaN", "Infinity"])
def test_impossible_numbers_are_rejected(api, field, value):
    import json

    raw = json.dumps(reading("norte")).replace(f'"{field}": ', f'"{field}": {value}, "_": ')
    response = api.post("/measurements", "duena", content=raw, headers={"Content-Type": "application/json"})
    assert response.status_code == 422, response.text
    assert api.rows(Measurement) == 0


def test_history_limit_reads_only_what_it_returns(api):
    api.add_history("norte", 400)
    api.statements.clear()
    rows = api.get("/history/norte", "duena", params={"limit": 5}).json()
    assert [r["turbidity"] for r in rows] == [395, 396, 397, 398, 399]
    assert any("FROM measurements" in s and "LIMIT" in s for s in api.statements)


def test_status_list_does_not_query_per_pond(api):
    for pond in ("norte", "sur", "ajeno"):
        api.add_history(pond, 3)
    api.statements.clear()
    rows = api.get("/status", "admin").json()
    assert {r["pond_id"] for r in rows} == {"norte", "sur", "ajeno"}
    assert all(r["turbidity"] == 2 for r in rows)
    assert len(api.statements) <= 3, api.statements


def test_alert_list_does_not_query_per_alert(api):
    for i in range(6):
        api.post("/ponds", "duena", json={"pond_id": f"p{i}"})
        api.post("/measurements", "duena", json=reading(f"p{i}", CRITICAL))
    api.statements.clear()
    assert len(api.get("/alerts", "duena").json()) == 6
    assert len(api.statements) <= 4, api.statements


def test_timestamps_say_they_are_utc(api):
    body = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()
    for value in (body["measurement"]["timestamp"], body["alert"]["created_at"], api.get("/ponds/norte", "duena").json()["last_update"]):
        assert value.endswith("Z"), value


# ── Configuracion ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("editor", ["tecnico", "admin"])
def test_limits_saved_by_others_are_the_ones_used_in_the_analysis(api, editor):
    saved = api.put("/settings/ponds/norte", editor, json={"ph_max": 7.0})
    assert saved.status_code == 200, saved.text
    result = api.post("/measurements", "duena", json=reading("norte", ph=7.5)).json()
    assert result["analysis"]["is_anomaly"] is True
    assert api.get("/settings/ponds/norte", "duena").json()["effective"]["ph_max"] == 7.0


def test_new_pond_limits_start_from_the_general_ones(api):
    api.put("/settings", "duena", json={"ph_min": 6.1})
    body = api.put("/settings/ponds/norte", "duena", json={"ph_max": 8.0}).json()
    assert body["effective"]["ph_min"] == 6.1


def test_reading_settings_does_not_create_an_override(api):
    api.get("/settings/norte", "duena")
    api.get("/settings/ponds/norte", "duena")
    api.put("/settings", "duena", json={"ph_max": 7.9})
    body = api.get("/settings/ponds/norte", "duena").json()
    assert body["override"] is None
    assert body["effective"]["ph_max"] == 7.9


def test_pond_can_go_back_to_the_general_settings(api):
    api.put("/settings/ponds/norte", "duena", json={"ph_max": 7.0})
    body = api.delete("/settings/ponds/norte", "duena").json()
    assert body["override"] is None
    assert body["effective"]["ph_max"] == 8.5


def test_frequency_and_notifications_are_saved(api):
    api.put("/settings", "duena", json={
        "aiConfig": {"inferenceFrequency": 5},
        "notifications": {"autoAlerts": False, "emailNotifications": True},
    })
    body = api.get("/settings", "duena").json()
    assert body["aiConfig"]["inferenceFrequency"] == 5
    assert body["notifications"] == {"autoAlerts": False, "emailNotifications": True}


def test_automatic_alerts_can_be_turned_off(api):
    api.put("/settings", "duena", json={"notifications": {"autoAlerts": False, "emailNotifications": False}})
    body = api.post("/measurements", "duena", json=reading("norte", CRITICAL)).json()
    assert body["analysis"]["severity"] == "high"
    assert body["alert"] is None
    assert api.get("/alerts", "duena").json() == []


def test_partial_change_cannot_cross_the_limits(api):
    api.put("/settings", "duena", json={"ph_min": 6.5, "ph_max": 7.0})
    assert api.put("/settings", "duena", json={"ph_min": 7.5}).status_code == 422
    assert api.get("/settings", "duena").json()["ph_min"] == 6.5


# ── Dispositivos ─────────────────────────────────────────────────────────────

def test_everyone_with_access_sees_the_sensors_of_the_pond(api):
    for user in ("duena", "tecnico", "lector", "admin"):
        assert [d["device_id"] for d in api.get("/devices", user).json()] == ["sensor-1"], user
    assert api.get("/devices", "otra").json() == []


def test_silent_sensor_is_not_online(api):
    from tests.dbkit import utc

    with api.Session() as db:
        db.query(Device).update({"last_seen": utc(days=3)})
        db.commit()
    device = api.get("/edge/devices/sensor-1", "duena").json()
    assert device["is_online"] is False
    assert device["status"] == "offline"


def test_device_history_only_has_real_records(api):
    history = api.get("/edge/devices/sensor-1/history", "duena", params={"limit": 50}).json()
    assert [row["battery_percent"] for row in history] == [80]
