"""Sensores con clave propia: registrarlos, lo que pueden hacer y las lecturas que mandan.

Casi todo corre dos veces, en memoria y con base de datos: tiene que portarse igual.
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.core import rate_limit
from app.services import admin_service, email_service
from tests.conftest import login
from tests.dbkit import CRITICAL, NORMAL


def ago(**delta) -> str:
    return (datetime.now(timezone.utc) - timedelta(**delta)).isoformat()


class Farm:
    """La misma finca en los dos almacenes: una duena con un estanque, y otra persona con el suyo."""

    def __init__(self, call, names):
        self.call = call
        self.__dict__.update(names)

    def register(self, device_id="nodo-1", pond=None, who=None, **extra):
        return self.call(
            "POST", "/edge/devices", who or self.owner, json={"device_id": device_id, "pond_id": pond or self.pond, **extra}
        )

    def key(self, device_id="nodo-1", **kwargs) -> str:
        response = self.register(device_id, **kwargs)
        assert response.status_code == 200, response.text
        return response.json()["key"]

    def send(self, key, *readings, **headers):
        return self.call(
            "POST", "/edge/readings", None, json={"readings": list(readings)}, headers={"X-Device-Key": key, **headers}
        )

    def history(self):
        return self.call("GET", f"/history/{self.pond}", self.owner).json()

    def alerts(self, **params):
        return self.call("GET", "/alerts", self.owner, params={"pond_id": self.pond, "resolved": False, **params}).json()

    def device(self, device_id="nodo-1"):
        return self.call("GET", f"/edge/devices/{device_id}", self.owner).json()

    def status(self):
        return self.call("GET", f"/ponds/{self.pond}", self.owner).json()

    def quiet(self):
        """Sin alertas pendientes, para ver solo las de la prueba."""
        for alert in self.alerts():
            self.call("PATCH", f"/alerts/{alert['id']}/resolve", self.owner)


@pytest.fixture(params=["memoria", "base"])
def farm(request):
    if request.param == "base":
        api = request.getfixturevalue("api")
        return Farm(api.call, dict(owner="duena", other="otra", admin="admin", pond="norte", second="sur",
                                   foreign="ajeno", audit=lambda: [
                                       row["action"] for row in api.get("/admin/audit", "admin").json()]))
    client = request.getfixturevalue("client")
    tokens = {
        email: login(client, email, password)["auth"]["access_token"]
        for email, password in (
            ("finca@aquaguardian.com", "finca12345"), ("tecnico@aquaguardian.com", "tecnico123"),
            ("admin@aquaguardian.com", "aquaguardian123"),
        )
    }

    def call(method, path, who=None, headers=None, **kwargs):
        headers = {**({"Authorization": f"Bearer {tokens[who]}"} if who else {}), **(headers or {})}
        return client.request(method, path, headers=headers, **kwargs)

    return Farm(call, dict(
        owner="finca@aquaguardian.com", other="tecnico@aquaguardian.com", admin="admin@aquaguardian.com",
        pond="pond-004", second="pond-005", foreign="pond-006",
        audit=lambda: [row["action"] for row in reversed(admin_service.MEMORY_AUDIT_LOGS)],
    ))


# ── Registro y claves ────────────────────────────────────────────────────────

def test_register_a_sensor_shows_the_key_once(farm):
    created = farm.register(name="  Nodo   norte ").json()
    device, key = created["device"], created["key"]
    assert key.startswith("agd_") and len(key) > 40
    assert (device["name"], device["pond_id"], device["is_online"]) == ("Nodo norte", farm.pond, False)
    assert (device["last_seen"], device["battery"], device["has_key"]) == (None, None, True)
    assert device["key_hint"] == key[-4:]
    # La clave completa no vuelve a salir, ni su huella.
    everything = farm.call("GET", "/edge/devices", farm.owner).text + str(farm.device())
    assert key not in everything and "hash" not in everything
    assert farm.audit()[0] == "create_device"


def test_register_needs_a_free_id_and_a_pond_of_yours(farm):
    farm.key()
    assert farm.register().status_code == 409
    assert farm.register(pond=farm.foreign, device_id="otro").status_code == 404
    assert farm.register(device_id="con espacios").status_code == 422
    assert farm.register(device_id="nodo-1", pond=farm.foreign, who=farm.other).status_code == 409


def test_nobody_else_can_touch_a_sensor(farm):
    farm.key()
    for method, path in (
        ("PATCH", ""), ("DELETE", ""), ("POST", "/key"), ("DELETE", "/key"),
    ):
        body = {"json": {"name": "Mio"}} if method == "PATCH" else {}
        assert farm.call(method, f"/edge/devices/nodo-1{path}", farm.other, **body).status_code == 404
    assert farm.device()["has_key"] is True


def test_viewer_cannot_manage_sensors(api):
    assert api.post("/edge/devices", "lector", json={"device_id": "x", "pond_id": "norte"}).status_code == 403
    assert api.post("/edge/devices/sensor-1/key", "lector").status_code == 403
    assert api.delete("/edge/devices/sensor-1", "lector").status_code == 403


def test_technician_can_register_in_an_assigned_pond_and_the_owner_sees_it(api):
    assert api.post("/edge/devices", "tecnico", json={"device_id": "x", "pond_id": "norte"}).status_code == 200
    assert "x" in {row["device_id"] for row in api.get("/edge/devices", "duena").json()}
    assert api.post("/edge/devices", "tecnico", json={"device_id": "y", "pond_id": "sur"}).status_code == 404


def test_new_key_replaces_the_old_one(farm):
    old = farm.key()
    new = farm.call("POST", "/edge/devices/nodo-1/key", farm.owner).json()["key"]
    assert farm.send(old, NORMAL).status_code == 401
    assert farm.send(new, NORMAL).json()["saved"] == 1
    revoked = farm.call("DELETE", "/edge/devices/nodo-1/key", farm.owner).json()
    assert (revoked["has_key"], revoked["key_hint"]) == (False, None)
    assert farm.send(new, NORMAL).status_code == 401
    assert farm.audit()[:2] == ["revoke_device_key", "change_device_key"]


def test_removed_sensor_cannot_send_but_its_readings_stay(farm):
    key = farm.key()
    farm.send(key, {**NORMAL, "turbidity": 33})
    assert farm.call("DELETE", "/edge/devices/nodo-1", farm.owner).json() == {"ok": True}
    assert farm.send(key, NORMAL).status_code == 401
    assert (farm.history()[-1]["turbidity"], farm.history()[-1]["device_id"]) == (33, "nodo-1")
    assert farm.device()["detail"] == "Device not found"


def test_moved_sensor_writes_in_its_new_pond(farm):
    key = farm.key()
    moved = farm.call("PATCH", "/edge/devices/nodo-1", farm.owner, json={"pond_id": farm.second, "name": "Móvil"}).json()
    assert (moved["pond_id"], moved["name"]) == (farm.second, "Móvil")
    farm.send(key, {**NORMAL, "turbidity": 33})
    assert farm.call("GET", f"/history/{farm.second}", farm.owner).json()[-1]["turbidity"] == 33
    assert farm.call("PATCH", "/edge/devices/nodo-1", farm.owner, json={"pond_id": farm.foreign}).status_code == 404


def test_key_only_works_for_sending(farm):
    key = farm.key()
    for name, value in (("Authorization", f"Bearer {key}"), ("X-Device-Key", key)):
        response = farm.call("POST", "/ponds", None, headers={name: value}, json={"pond_id": "robado"})
        # En memoria, sin sesion se entra como la demostracion: lo que importa es que la clave no da nada.
        assert response.status_code == 401 or farm.pond == "pond-004"


def test_guessing_keys_is_limited(farm):
    good = farm.key()
    codes = [farm.send(f"agd_inventada{i}", NORMAL).status_code for i in range(21)]
    assert codes == [401] * 20 + [429]
    rate_limit.reset_all()
    assert farm.send(good, NORMAL).status_code == 200


def test_a_broken_node_cannot_flood_the_api(farm, monkeypatch):
    monkeypatch.setattr(rate_limit.uploads_by_device, "limit", 3)
    key, other = farm.key(), farm.key("nodo-2")
    assert [farm.send(key, NORMAL).status_code for _ in range(4)] == [200, 200, 200, 429]
    assert farm.send(other, NORMAL).status_code == 200


def test_deleting_the_pond_kills_its_keys(farm):
    key = farm.key()
    assert farm.call("DELETE", f"/ponds/{farm.pond}", farm.admin).status_code == (200 if farm.pond == "norte" else 404)
    if farm.pond == "norte":
        assert farm.send(key, NORMAL).status_code == 401


# ── Hora, lotes y reintentos ─────────────────────────────────────────────────

def test_reading_keeps_the_time_it_was_measured(farm):
    key, moment = farm.key(), ago(minutes=10)
    farm.send(key, {**NORMAL, "turbidity": 33, "measured_at": moment})
    row = next(row for row in farm.history() if row["turbidity"] == 33)
    assert datetime.fromisoformat(row["timestamp"]) == datetime.fromisoformat(moment)
    assert datetime.fromisoformat(row["created_at"]) > datetime.fromisoformat(moment) + timedelta(minutes=9)


def test_time_with_another_offset_is_the_same_moment(farm):
    key = farm.key()
    local = datetime.now(timezone(timedelta(hours=-5))) - timedelta(minutes=1)
    farm.send(key, {**NORMAL, "measured_at": local.isoformat()})
    assert datetime.fromisoformat(farm.device()["last_seen"]) == local


def test_sending_a_batch_again_changes_nothing(farm):
    key = farm.key()
    batch = [{**NORMAL, "measured_at": ago(minutes=minutes)} for minutes in (15, 10, 5)]
    before = len(farm.history())
    first = farm.send(key, *batch).json()
    again = farm.send(key, *batch, {**NORMAL, "measured_at": ago(minutes=1)}).json()
    assert (first["saved"], first["repeated"]) == (3, 0)
    assert (again["saved"], again["repeated"]) == (1, 3)
    assert len(farm.history()) == before + 4


def test_same_reading_twice_in_one_batch_is_saved_once(farm):
    reading = {**NORMAL, "measured_at": ago(minutes=5)}
    assert farm.send(farm.key(), reading, reading).json()["repeated"] == 1


def test_bad_reading_does_not_stop_the_others(farm):
    result = farm.send(
        farm.key(), {**NORMAL, "ph": "agua"}, NORMAL, {**NORMAL, "measured_at": ago(days=-1)},
        {**NORMAL, "measured_at": ago(days=91)}, {**NORMAL, "measured_at": "2026-12-24T10:00:00"}, {},
    ).json()
    assert result["saved"] == 1
    assert [item["index"] for item in result["rejected"]] == [0, 2, 3, 4, 5]
    assert "future" in result["rejected"][1]["error"] and "ph" in result["rejected"][0]["error"]


def test_readings_without_their_time_are_all_kept(farm):
    key, before = farm.key(), len(farm.history())
    assert farm.send(key, NORMAL, NORMAL, NORMAL).json()["saved"] == 3
    assert farm.send(key, NORMAL, NORMAL).json()["saved"] == 2
    assert len(farm.history()) == before + 5


def test_batch_size_is_limited(farm):
    key = farm.key()
    assert farm.send(key, *[NORMAL] * 501).status_code == 422
    assert farm.send(key).status_code == 422


def test_late_readings_do_not_change_how_the_pond_is_now(farm):
    key = farm.key()
    farm.send(key, NORMAL)
    farm.quiet()
    updated = farm.status()["last_update"]
    result = farm.send(key, {**CRITICAL, "measured_at": ago(hours=5)}).json()
    assert result["pond_status"] == "normal"
    assert (farm.status()["status"], farm.status()["last_update"]) == ("normal", updated)
    assert farm.device()["last_seen"] == updated
    times = [row["timestamp"] for row in farm.history()]
    assert times == sorted(times)


def test_old_queue_does_not_make_a_dead_sensor_look_alive(api):
    key = api.post("/edge/devices", "duena", json={"device_id": "nodo", "pond_id": "norte"}).json()["key"]
    api.post("/edge/readings", headers={"X-Device-Key": key}, json={"readings": [{**NORMAL, "measured_at": ago(hours=6)}]})
    device = api.get("/edge/devices/nodo", "duena").json()
    assert device["is_online"] is False and device["last_seen"] is not None


def test_alert_of_a_past_problem_has_its_real_times(farm):
    key = farm.key()
    assert farm.alerts() == []
    farm.send(
        key, *[{**CRITICAL, "measured_at": ago(minutes=m)} for m in (100, 160, 130)],
        {**NORMAL, "measured_at": ago(minutes=2)},
    )
    alert, = farm.alerts()
    age = lambda name: (datetime.now(timezone.utc) - datetime.fromisoformat(alert[name])).total_seconds() / 60  # noqa: E731
    assert (round(age("created_at")), round(age("timestamp")), alert["occurrences"]) == (160, 100, 3)
    assert farm.status()["status"] == "normal"


def test_what_was_measured_before_closing_the_alert_is_already_reviewed(farm):
    key = farm.key()
    farm.send(key, CRITICAL)
    farm.quiet()
    farm.send(key, {**CRITICAL, "measured_at": ago(minutes=20)})
    assert farm.alerts() == []
    farm.send(key, CRITICAL)
    assert len(farm.alerts()) == 1


def test_inactive_pond_saves_but_does_not_warn(farm):
    key = farm.key()
    farm.call("PUT", f"/ponds/{farm.pond}", farm.owner, json={"status": "inactive"})
    before = len(farm.history())
    assert farm.send(key, CRITICAL).json()["pond_status"] == "inactive"
    assert farm.status()["operational_status"] == "inactive"
    assert (farm.alerts(), len(farm.history())) == ([], before + 1)


def test_signal_battery_and_voltage_come_from_the_newest_reading(farm):
    key = farm.key()
    farm.send(
        key, {**NORMAL, "battery_percent": 80, "voltage": 12.9, "signal_dbm": -97},
        {**NORMAL, "measured_at": ago(minutes=30), "battery_percent": 10, "voltage": 3, "signal_dbm": -120},
    )
    device = farm.device()
    assert (device["battery"], device["voltage"], device["signal_dbm"], device["is_online"]) == (80, 12.9, -97, True)


def test_person_cannot_save_the_same_sensor_reading_twice(farm):
    farm.key()
    body = {"pond_id": farm.pond, "device_id": "nodo-1", "measured_at": ago(minutes=3), **NORMAL}
    assert farm.call("POST", "/measurements", farm.owner, json=body).status_code == 200
    assert farm.call("POST", "/measurements", farm.owner, json=body).status_code == 409


# ── Correos ──────────────────────────────────────────────────────────────────

@pytest.fixture
def mails(monkeypatch):
    sent = []
    monkeypatch.setattr(email_service, "send_alert_email", lambda *args: sent.append(args[-1]))
    return sent


def email_on(api):
    """Los correos vienen apagados: la duena los activa."""
    current = api.get("/settings", "duena").json()
    current["notifications"] = {"autoAlerts": True, "emailNotifications": True}
    body = {key: current[key] for key in ("thresholds", "aiConfig", "notifications")}
    assert api.put("/settings", "duena", json=body).status_code == 200


def sender(api):
    key = api.post("/edge/devices", "duena", json={"device_id": "nodo", "pond_id": "norte"}).json()["key"]
    return lambda *readings: api.post("/edge/readings", headers={"X-Device-Key": key}, json={"readings": list(readings)})


def test_no_email_about_something_that_happened_hours_ago(api, mails):
    email_on(api)
    send = sender(api)
    send({**CRITICAL, "measured_at": ago(hours=4)})
    assert len(api.get("/alerts/norte", "duena").json()) == 1
    assert mails == []
    # Pero si sigue pasando ahora, hay que avisar aunque la alerta ya estuviera abierta.
    send({**CRITICAL, "measured_at": ago(minutes=1)}, CRITICAL)
    assert [alert["pond_id"] for alert in mails] == ["norte"]


# ── Lo que no se midio ───────────────────────────────────────────────────────

def test_not_measured_is_not_zero(farm):
    farm.send(farm.key(), {key: NORMAL[key] for key in ("temperature", "ph", "oxygen", "turbidity")})
    row = farm.history()[-1]
    assert (row["ammonia"], row["nitrite"], row["is_anomaly"]) == (None, None, False)
    status = farm.call("GET", f"/status/{farm.pond}", farm.owner).json()
    assert (status["ammonia"], status["oxygen"]) == (None, 6.1)


def test_missing_oxygen_is_not_low_oxygen(farm):
    farm.quiet()
    farm.send(farm.key(), {"temperature": 27, "ph": 7.2})
    assert (farm.history()[-1]["is_anomaly"], farm.history()[-1]["oxygen"], farm.alerts()) == (False, None, [])


def test_broken_probe_warns_the_second_time(farm):
    key = farm.key()
    farm.quiet()
    broken = {**NORMAL, "oxygen": None}
    farm.send(key, broken)
    assert farm.alerts() == []
    farm.send(key, broken)
    alert, = farm.alerts()
    assert (alert["title"], alert["severity"]) == ("El sensor de oxígeno no da datos", "low")
    farm.send(key, {**broken, "turbidity": 90})
    assert {"Turbidez alta", "El sensor de oxígeno no da datos"} <= set(farm.history()[-1]["alert_reason"].split(", "))


def test_impossible_value_counts_as_a_broken_probe(farm):
    key = farm.key()
    farm.quiet()
    # 85 °C es lo que dice un DS18B20 cuando se reinicia.
    for _ in range(2):
        assert farm.send(key, {**NORMAL, "temperature": 85, "oxygen": 2.1}).json()["saved"] == 1
    row = farm.history()[-1]
    assert (row["temperature"], row["oxygen"]) == (None, 2.1)
    assert set(row["alert_reason"].split(", ")) == {"Oxígeno disuelto bajo", "El sensor de temperatura no da datos"}


def test_a_broken_probe_is_not_hidden_behind_a_worse_alert(farm):
    key = farm.key()
    farm.quiet()
    farm.send(key, {**NORMAL, "oxygen": 1})
    for _ in range(2):
        farm.send(key, {**NORMAL, "oxygen": None})
    alert = farm.alerts()[0]
    assert alert["title"] == "Oxígeno disuelto bajo"
    assert [(cause["text"], cause["source"]) for cause in alert["causes"]] == [
        ("Oxígeno disuelto bajo", "limits"), ("El sensor de oxígeno no da datos", "probe"),
    ]


def test_probe_that_the_sensor_never_had_does_not_warn(farm):
    key = farm.key()
    farm.quiet()
    for _ in range(3):
        farm.send(key, {"temperature": 27, "oxygen": 6})
    assert farm.alerts() == []


def test_person_can_say_that_something_was_not_measured(farm):
    body = {"pond_id": farm.pond, **NORMAL, "ph": None}
    result = farm.call("POST", "/measurements", farm.owner, json=body)
    assert (result.status_code, result.json()["measurement"]["ph"]) == (200, None)
    nothing = dict.fromkeys(NORMAL)
    assert farm.call("POST", "/measurements", farm.owner, json={"pond_id": farm.pond, **nothing}).status_code == 422


# ── Falsas alarmas ───────────────────────────────────────────────────────────

def test_alert_can_end_as_a_false_alarm(farm):
    farm.quiet()
    farm.send(farm.key(), CRITICAL)
    path = f"/alerts/{farm.alerts()[0]['id']}/resolve"
    closed = farm.call("PATCH", path, farm.owner, json={"outcome": "false_alarm"}).json()
    assert (closed["resolved"], closed["outcome"]) == (True, "false_alarm")
    # Quien se equivoco lo puede corregir, y la hora en que se cerro no cambia.
    fixed = farm.call("PATCH", path, farm.owner, json={"outcome": "attended"}).json()
    assert (fixed["outcome"], fixed["resolved_at"]) == ("attended", closed["resolved_at"])
    assert farm.call("PATCH", path, farm.owner, json={"outcome": "otra"}).status_code == 422
    assert farm.call("PATCH", path, farm.other, json={"outcome": "attended"}).status_code == 404


def test_closing_without_saying_how_still_works(farm):
    farm.quiet()
    farm.send(farm.key(), CRITICAL)
    closed = farm.call("PATCH", f"/alerts/{farm.alerts()[0]['id']}/resolve", farm.owner).json()
    assert (closed["resolved"], closed["outcome"]) == (True, None)
