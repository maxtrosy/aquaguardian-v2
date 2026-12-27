"""El pronostico del estanque: que avisa, cuando se calla y como se mezcla con los limites."""

import json
import os
import sys
from datetime import datetime, timedelta
from math import pi, sin
from random import Random

import pytest

from app.core import clock
from app.ml import features, forecaster
from app.models.measurement import Measurement
from app.repositories import measurements_repository
from app.services import demo_store, forecast_service
from app.services.anomaly_service import analyze_measurement

DAYBREAK = datetime(2026, 3, 10, 11)      # 6:00 en Colombia


@pytest.fixture(autouse=True)
def model_on(monkeypatch):
    monkeypatch.setattr(forecast_service.settings, "use_ml_model", True)
    forecast_service._load.cache_clear()
    yield
    forecast_service._load.cache_clear()


def water(moment: datetime, random: Random) -> dict:
    """Un estanque tranquilo: el sol sube la temperatura, el oxigeno y el pH, y la noche los baja."""
    hour = (moment.hour + moment.minute / 60 + forecast_service.LOCAL_UTC_OFFSET) % 24
    day = sin(2 * pi * (hour - 9.5) / 24)
    return {
        "temperature": 27 + 1.1 * day + random.gauss(0, 0.05),
        "ph": 7.4 + 0.22 * day + random.gauss(0, 0.015),
        "oxygen": 7.2 + 1.7 * day + random.gauss(0, 0.07),
        "turbidity": 16 + random.gauss(0, 0.5),
        "nitrite": 0.06 + random.gauss(0, 0.004),
        "ammonia": 0.09 + random.gauss(0, 0.005),
    }


def history(now: datetime, hours: float = 78, every: int = 30, seed: int = 1):
    random, moment, rows = Random(seed), now - timedelta(hours=hours), []
    while moment < now:
        rows.append((moment, tuple(water(moment, random)[name] for name in features.VARIABLES)))
        moment += timedelta(minutes=every)
    return rows


def check(now=DAYBREAK, rows=None, **changes):
    reading = {"pond_id": "norte", **water(now, Random(99))}
    reading.update({name: change(reading[name]) if callable(change) else change for name, change in changes.items()})
    return forecast_service.check(reading["pond_id"], reading, now, history(now) if rows is None else rows)


def codes(findings):
    return [finding.code for finding in findings]


# ── Que avisa ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("hour", range(0, 24, 3))
def test_an_ordinary_reading_is_not_strange_at_any_hour(hour):
    assert check(DAYBREAK + timedelta(hours=hour)) == []


@pytest.mark.parametrize("change, code", [
    ({"oxygen": lambda v: v - 2.2}, "oxygen_unusual_low"),
    ({"oxygen": lambda v: v + 3.5}, "oxygen_unusual_high"),
    ({"ph": lambda v: v - 0.6}, "ph_unusual_low"),
    ({"temperature": lambda v: v - 3.5}, "temperature_unusual_low"),
    ({"turbidity": 38}, "turbidity_unusual_high"),
    ({"ammonia": 0.35}, "ammonia_unusual_high"),
])
def test_warns_of_a_strange_value_that_is_still_inside_the_limits(change, code):
    now = DAYBREAK + timedelta(hours=9)
    assert not analyze_measurement({"pond_id": "norte", **water(now, Random(99)), **{
        name: value(water(now, Random(99))[name]) if callable(value) else value for name, value in change.items()
    }})["is_anomaly"]
    assert codes(check(now, **change)) == [code]


def test_the_same_oxygen_is_normal_at_dawn_and_strange_in_the_afternoon():
    at_dawn = water(DAYBREAK, Random(99))["oxygen"]
    assert check(DAYBREAK, oxygen=at_dawn) == []
    assert codes(check(DAYBREAK + timedelta(hours=9), oxygen=at_dawn)) == ["oxygen_unusual_low"]


def test_cleaner_water_than_expected_is_not_a_problem():
    assert check(turbidity=2, ammonia=0, nitrite=0) == []


def test_says_the_value_and_what_was_expected():
    finding = check(DAYBREAK + timedelta(hours=9), oxygen=5.0)[0]
    assert finding.detail.startswith("Oxígeno disuelto en 5 mg/L (a esta hora se esperaba entre ")
    low, high = map(float, finding.detail.rstrip(")").split("entre ")[1].split(" y "))
    assert 5.0 < low < 8.5 < high


def test_a_sensor_that_repeats_the_same_number_is_stuck():
    now = DAYBREAK
    rows = [(at, (v[0], 7.31, *v[2:]) if at >= now - timedelta(hours=13) else v) for at, v in history(now)]
    assert "ph_stuck" in codes(check(now, rows, ph=7.31))
    assert "ph_unusual_low" not in codes(check(now, rows, ph=7.31))


# ── Cuando se calla ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("rows", [
    [],
    history(DAYBREAK, hours=30),                                   # todavia no conoce el estanque
    history(DAYBREAK, hours=78, every=600),                        # muy pocas lecturas
    history(DAYBREAK - timedelta(hours=12), hours=66),             # el sensor llevaba medio dia sin enviar
])
def test_says_nothing_without_enough_history(rows):
    assert check(rows=rows, oxygen=4.5) is None


def test_a_sensor_that_was_never_there_is_not_compared():
    rows = [(at, (*v[:4], 0.0, 0.0)) for at, v in history(DAYBREAK)]
    assert check(rows=rows, nitrite=0.3, ammonia=0.3) == []


def without(rows, variables, when=lambda at: True):
    places = [features.VARIABLES.index(name) for name in variables]
    return [(at, tuple(None if i in places and when(at) else x for i, x in enumerate(v))) for at, v in rows]


def test_a_value_that_is_missing_now_is_not_strange():
    assert check(DAYBREAK + timedelta(hours=9), oxygen=None, ph=None) == []


def test_a_pond_without_a_probe_still_has_a_forecast_of_the_others():
    now = DAYBREAK + timedelta(hours=9)
    rows = without(history(now), ("ph", "nitrite", "ammonia"))
    missing = {"ph": None, "nitrite": None, "ammonia": None}
    assert check(now, rows, **missing) == []
    assert codes(check(now, rows, **missing, oxygen=lambda v: v - 2.6)) == ["oxygen_unusual_low"]
    assert check(now, rows, ph=4.0, nitrite=0.3, ammonia=0.3) == []


def test_a_probe_that_comes_back_is_not_compared_with_old_values():
    now = DAYBREAK + timedelta(hours=9)
    rows = without(history(now), ("oxygen",), lambda at: at > now - timedelta(hours=9))
    assert check(now, rows, oxygen=3.5) == []
    # Las demas sondas no dejaron de medir: se siguen comparando.
    assert codes(check(now, rows, oxygen=3.5, turbidity=38)) == ["turbidity_unusual_high"]


def test_scattered_gaps_do_not_blind_the_forecast():
    now, random = DAYBREAK + timedelta(hours=9), Random(3)
    rows = without(history(now), features.VARIABLES[:4], lambda at: random.random() < 0.15)
    assert check(now, rows) == []
    assert codes(check(now, rows, oxygen=lambda v: v - 2.4)) == ["oxygen_unusual_low"]


def test_a_stuck_sensor_is_noticed_between_gaps():
    rows = [(at, (v[0], 7.31, *v[2:]) if at >= DAYBREAK - timedelta(hours=13) else v) for at, v in history(DAYBREAK)]
    gaps = iter(range(len(rows)))
    rows = without(rows, ("ph",), lambda at: next(gaps) % 4 == 0)
    assert "ph_stuck" in codes(check(rows=rows, ph=7.31))


def test_false_alarms_of_a_cause_make_it_harder_to_warn():
    now = DAYBREAK + timedelta(hours=9)

    def ask(less_oxygen, tolerance):
        reading = water(now, Random(99))
        reading["oxygen"] -= less_oxygen
        return codes(forecast_service.check("norte", reading, now, history(now), tolerance))

    assert ask(1.2, {}) == ask(1.2, {"oxygen_unusual_high": 2.0}) == ["oxygen_unusual_low"]
    assert ask(1.2, {"oxygen_unusual_low": 2.0}) == []
    assert ask(3, {"oxygen_unusual_low": 2.0}) == ["oxygen_unusual_low"]


def test_a_noisy_pond_needs_a_larger_difference():
    random = Random(5)
    rows = [(at, (*v[:2], v[2] + random.gauss(0, 0.9), *v[3:])) for at, v in history(DAYBREAK)]
    change = {"oxygen": lambda v: v - 1.6}
    quiet = check(DAYBREAK, **change)
    forecast_service._load.cache_clear()
    assert codes(quiet) == ["oxygen_unusual_low"]
    assert check(DAYBREAK, rows, **change) == []


def test_the_reading_is_analyzed_even_if_the_forecast_breaks(monkeypatch):
    def broken(*_args):
        raise ZeroDivisionError

    monkeypatch.setattr(forecaster.Forecaster, "check", broken)
    assert check(oxygen=4.5) is None


def test_works_only_with_the_limits_if_the_weights_are_missing(client, monkeypatch, tmp_path):
    missing = forecaster.load(str(tmp_path / "nothing.json"))
    monkeypatch.setattr(forecaster, "load", lambda: missing)
    assert client.get("/ml/status").json()["engine"] == "rules-fallback"
    assert check(oxygen=4.5) is None


# ── Junto con los limites ────────────────────────────────────────────────────

def strange(code="oxygen_unusual_low", variable="oxygen", risk=0.7):
    return forecast_service.Finding(code, variable, risk, "detalle")


NORMAL = {"temperature": 27, "ph": 7.2, "oxygen": 6.1, "turbidity": 18, "nitrite": 0.05, "ammonia": 0.08}


def test_alone_it_never_calls_a_reading_critical():
    result = analyze_measurement(NORMAL, forecast=[strange(), strange("ph_unusual_low", "ph")])
    assert (result["is_anomaly"], result["severity"], result["status"]) == (True, "medium", "warning")
    assert result["messages"] == ["Oxígeno disuelto más bajo de lo esperado", "pH más bajo de lo esperado"]


def test_a_quiet_forecast_does_not_hide_a_broken_limit():
    result = analyze_measurement({**NORMAL, "oxygen": 0.5}, forecast=[])
    assert (result["severity"], result["flags"]) == ("high", ["oxygen_low"])


def test_a_broken_limit_is_not_explained_twice():
    result = analyze_measurement({**NORMAL, "oxygen": 3.8}, forecast=[strange(), strange("ph_unusual_low", "ph", 0.2)])
    assert result["flags"] == ["oxygen_low", "ph_unusual_low"]


def test_every_finding_has_its_text():
    possible = {f"{name}_unusual_high" for name in features.VARIABLES}
    possible |= {f"{name}_unusual_low" for name, warn in zip(features.VARIABLES, forecaster.WARN_WHEN_LOWER) if warn}
    possible |= {f"{features.VARIABLES[v]}_stuck" for v in forecaster.CAN_GET_STUCK}
    assert possible == set(forecast_service.TEXTS)


# ── Dentro de la API ─────────────────────────────────────────────────────────

def save_history(api, pond_id="norte"):
    with api.Session() as db:
        for moment, values in history(clock.utc_now()):
            row = dict(zip(features.VARIABLES, values))
            db.add(Measurement(pond_id=pond_id, timestamp=moment, created_at=moment, dissolved_oxygen=row["oxygen"], **row))
        db.commit()


def test_saved_reading_and_alert_explain_what_was_strange(api):
    save_history(api)
    reading = {"pond_id": "norte", **water(clock.utc_now(), Random(99))}
    calm = api.post("/measurements", "tecnico", json=reading).json()
    assert (calm["analysis"]["engine"], calm["analysis"]["is_anomaly"]) == ("rules+forecast", False)

    result = api.post("/measurements", "tecnico", json={**reading, "turbidity": 42}).json()
    assert result["analysis"]["flags"] == ["turbidity_unusual_high"]
    assert result["alert"]["title"] == "Turbidez más alta de lo esperado"
    assert "42 NTU" in result["alert"]["message"]
    latest = api.get("/ponds/norte/history", "duena").json()[-1]
    assert latest["alert_reason"] == "Turbidez más alta de lo esperado"
    assert latest["model_version"] == "pond-forecaster-v1"


def test_marking_false_alarms_teaches_that_pond(api):
    save_history(api)
    reading = {"pond_id": "norte", **water(clock.utc_now(), Random(99)), "turbidity": 33}
    seen = []
    for _ in range(5):
        alert = api.post("/measurements", "tecnico", json=reading).json()["alert"]
        seen.append(bool(alert))
        if alert:
            api.patch(f"/alerts/{alert['id']}/resolve", "duena", json={"outcome": "false_alarm"})
        # La lectura rara no puede volverse parte de lo normal: se quita del historial.
        with api.Session() as db:
            db.query(Measurement).filter(Measurement.turbidity == 33).delete()
            db.commit()
    assert seen[0] is True and seen[-1] is False
    # Los limites del estanque no se aflojan nunca.
    alert = api.post("/measurements", "tecnico", json={**reading, "turbidity": 80}).json()["alert"]
    assert alert["title"].startswith("Turbidez alta")


def test_a_batch_is_checked_reading_by_reading(api):
    save_history(api)
    key = api.post("/edge/devices", "duena", json={"device_id": "nodo", "pond_id": "norte"}).json()["key"]
    start = clock.utc_now() - timedelta(minutes=50)
    with api.Session() as db:
        db.query(Measurement).filter(Measurement.timestamp > start).delete()
        db.commit()
    batch = []
    for i in range(5):
        moment = start + timedelta(minutes=10 * (i + 1))
        batch.append({**water(moment, Random(i)), "measured_at": clock.iso(moment)})
    batch[3]["turbidity"] = 42
    sent = api.post("/edge/readings", headers={"X-Device-Key": key}, json={"readings": batch[::-1]}).json()
    assert (sent["saved"], sent["pond_status"]) == (5, "normal")
    rows = api.get("/ponds/norte/history", "duena").json()[-5:]
    assert {row["engine"] for row in rows} == {"rules+forecast"}
    assert [row["is_anomaly"] for row in rows] == [False, False, False, True, False]


def test_uses_the_history_of_that_pond_only(api):
    save_history(api, "sur")
    result = api.post("/measurements", "tecnico", json={"pond_id": "norte", **NORMAL}).json()
    assert result["analysis"]["engine"] == "rules-fallback"


def test_reads_the_long_history_only_now_and_then(api):
    save_history(api)
    reading = {"pond_id": "norte", **water(clock.utc_now(), Random(99))}
    api.post("/measurements", "tecnico", json=reading)
    now = clock.utc_now()
    assert now - forecast_service.history_start("norte", now) == timedelta(hours=features.WINDOW_HOURS)


def test_model_off_reads_only_the_last_two_hours(api, monkeypatch):
    since = []
    real = measurements_repository.recent_values
    monkeypatch.setattr(
        measurements_repository, "recent_values", lambda db, pond, start: since.append(start) or real(db, pond, start)
    )
    monkeypatch.setattr(forecast_service.settings, "use_ml_model", False)
    save_history(api)
    result = api.post("/measurements", "tecnico", json={"pond_id": "norte", **NORMAL, "turbidity": 42}).json()
    assert (result["analysis"]["engine"], result["analysis"]["is_anomaly"]) == ("rules-fallback", False)
    assert clock.utc_now() - since[0] < timedelta(hours=2, minutes=1)


def test_memory_mode_uses_the_forecast_too():
    from app.schemas.measurement import MeasurementCreate
    from app.services import data_service

    owner = demo_store.owner_of("pond-001")
    rows = demo_store.get_user_store(owner)["measurements"]["pond-001"]
    template = rows[-1]
    rows[:] = [
        {**template, "timestamp": clock.iso(moment), **dict(zip(features.VARIABLES, values))}
        for moment, values in history(clock.utc_now())
    ]
    payload = MeasurementCreate(pond_id="pond-001", **{**water(clock.utc_now(), Random(99)), "turbidity": 42})
    assert data_service.create_measurement(owner, payload)["analysis"]["flags"] == ["turbidity_unusual_high"]


def test_status_and_metadata_describe_the_forecast(client):
    status, metadata = client.get("/ml/status").json(), client.get("/ml/metadata").json()
    assert (status["engine"], status["model_available"]) == ("rules+forecast", True)
    assert metadata["forecast"]["trained_on"].startswith("simulated ponds")
    assert metadata["forecast"]["history_hours_needed"] == 48


# ── El archivo de pesos ──────────────────────────────────────────────────────

def test_weights_match_the_inputs_the_api_builds():
    with open(forecaster.WEIGHTS_FILE, encoding="utf-8") as file:
        weights = json.load(file)
    sizes = [len(weights["input_mean"])] + [len(layer["bias"]) for layer in weights["layers"]]
    assert sizes[0] == features.INPUTS
    assert sizes[-1] == 2 * len(features.VARIABLES)
    for layer, inputs in zip(weights["layers"], sizes):
        assert {len(row) for row in layer["weights"]} == {inputs}
    assert len(weights["limits"]) == len(weights["usual_error"]) == len(forecaster.HORIZONS)


def test_plain_python_gives_the_same_as_the_training_code():
    np = pytest.importorskip("numpy")
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "ml"))
    try:
        import train
    finally:
        sys.path.pop(0)
    with open(forecaster.WEIGHTS_FILE, encoding="utf-8") as file:
        weights = json.load(file)
    layers = [{name: np.array(array) for name, array in layer.items()} for layer in weights["layers"]]
    inputs = np.random.default_rng(0).normal(size=(20, features.INPUTS))
    change, spread = train.forward((np.array(weights["input_mean"]), np.array(weights["input_spread"]), layers), inputs)
    served = [forecaster.load().forward(row) for row in inputs.tolist()]
    assert np.allclose(change, [middle for middle, _ in served])
    assert np.allclose(spread, [size for _, size in served])
