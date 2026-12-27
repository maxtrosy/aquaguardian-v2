"""Peticiones simultaneas. Solo dicen algo en PostgreSQL: SQLite atiende de a una."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core import clock
from tests.dbkit import CRITICAL, reading

pytestmark = pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="necesita PostgreSQL")


def at_once(count, call):
    with ThreadPoolExecutor(count) as pool:
        return list(pool.map(call, range(count)))


def test_simultaneous_bad_readings_share_one_alert(api):
    headers = api.headers("duena")
    responses = at_once(6, lambda _: api.post("/measurements", headers=headers, json=reading("norte", CRITICAL)))
    assert [r.status_code for r in responses] == [200] * 6
    alert, = api.get("/alerts/norte", "duena").json()
    assert alert["occurrences"] == 6


def test_simultaneous_creation_of_the_same_pond(api):
    headers = api.headers("duena")
    responses = at_once(5, lambda _: api.post("/ponds", headers=headers, json={"pond_id": "nuevo"}))
    assert sorted(r.status_code for r in responses) == [200, 409, 409, 409, 409]


def test_reset_link_cannot_be_used_twice_at_the_same_time(api, monkeypatch):
    from app.services import email_service
    links = []
    monkeypatch.setattr(email_service, "send_password_reset_email", lambda _email, _name, url: links.append(url))
    api.post("/auth/forgot-password", json={"email": "duena@example.com"})
    token = links[0].split("token=")[1]
    responses = at_once(4, lambda i: api.post(
        "/auth/reset-password", json={"token": token, "password": f"clave-nueva-{i}"}
    ))
    assert sorted(r.status_code for r in responses) == [200, 400, 400, 400]


def test_a_retry_that_arrives_while_the_first_upload_is_saved(api):
    key = api.post("/edge/devices", "duena", json={"device_id": "nodo-01", "pond_id": "norte"}).json()["key"]
    readings = [
        {"temperature": 27, "ph": 7.3, "oxygen": 1.2, "turbidity": 18, "measured_at": clock.iso(clock.ago(minutes=5 * i))}
        for i in range(20)
    ]
    responses = at_once(5, lambda _: api.post("/edge/readings", headers={"X-Device-Key": key}, json={"readings": readings}))
    assert [r.status_code for r in responses] == [200] * 5
    assert sorted(r.json()["saved"] for r in responses) == [0, 0, 0, 0, 20]
    assert len(api.get("/history/norte", "duena").json()) == 20
    assert len(api.get("/alerts/norte", "duena").json()) == 1


def test_simultaneous_registration_of_the_same_sensor(api):
    headers = api.headers("duena")
    responses = at_once(5, lambda _: api.post("/edge/devices", headers=headers, json={"device_id": "nodo-01", "pond_id": "norte"}))
    assert sorted(r.status_code for r in responses) == [200, 409, 409, 409, 409]
