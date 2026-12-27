"""El modo en memoria tiene que cumplir las mismas reglas que la base de datos."""

import pytest

from app.core import rate_limit
from app.core.config import settings
from app.services import demo_store
from tests.conftest import auth_headers, login
from tests.dbkit import CRITICAL, reading

NEW = {"name": "Ana Pérez", "email": "ana@example.com", "password": "una-clave-larga"}


def register(client, **changes):
    return client.post("/auth/register", json={**NEW, **changes})


def test_registered_account_works_and_starts_empty(client):
    response = register(client)
    assert response.status_code == 201
    headers = auth_headers(response.json()["auth"]["access_token"])
    assert client.get("/ponds", headers=headers).json() == []
    assert client.get("/alerts", headers=headers).json() == []
    assert client.post("/ponds", headers=headers, json={"pond_id": "ana-1"}).status_code == 200
    assert login(client, NEW["email"], NEW["password"])["user"]["role"] == "owner"
    assert register(client).status_code == 409


def test_pond_id_is_unique_across_people(client, finca_headers):
    assert client.post("/ponds", headers=finca_headers, json={"pond_id": "pond-001"}).status_code == 409


def test_deactivated_user_loses_access(client, admin_headers, finca_headers):
    assert client.post("/admin/users/user-finca/deactivate", headers=admin_headers).status_code == 200
    assert client.get("/ponds", headers=finca_headers).status_code == 401
    credentials = {"email": "finca@aquaguardian.com", "password": "finca12345"}
    assert client.post("/auth/login", json=credentials).status_code == 403
    assert client.post("/admin/users/user-finca/activate", headers=admin_headers).status_code == 200
    assert client.post("/auth/login", json=credentials).status_code == 200


def test_changed_password_brings_a_new_session(client, finca_headers):
    payload = {"current_password": "finca12345", "new_password": "otra-clave-larga"}
    body = client.post("/auth/change-password", headers=finca_headers, json=payload).json()
    assert body["ok"] is True
    assert client.get("/ponds", headers=auth_headers(body["auth"]["access_token"])).status_code == 200
    assert login(client, "finca@aquaguardian.com", "otra-clave-larga")
    old = {"email": "finca@aquaguardian.com", "password": "finca12345"}
    assert client.post("/auth/login", json=old).status_code == 401


@pytest.mark.parametrize("role, status", [("viewer", 403), ("technician", 200)])
def test_assigned_pond_is_visible_and_its_role_decides_the_rest(client, admin_headers, tecnico_headers, role, status):
    path = "/admin/users/user-tecnico/pond-assignments"
    assert client.post(path, headers=admin_headers, json={"pond_id": "pond-002", "role": role}).status_code == 200
    ponds = {pond["pond_id"] for pond in client.get("/ponds", headers=tecnico_headers).json()}
    assert ponds == {"pond-002", "pond-006"}
    assert {item["pond_id"] for item in client.get("/alerts", headers=tecnico_headers).json()} == ponds
    assert client.post("/measurements", headers=tecnico_headers, json=reading("pond-002")).status_code == status
    assert client.patch("/alerts/alert-001/resolve", headers=tecnico_headers).status_code == status
    assert client.put("/settings/ponds/pond-002", headers=tecnico_headers, json={"ph_max": 8}).status_code == status


def test_repeated_bad_readings_keep_one_open_alert(client, finca_headers):
    for expected in (1, 2, 3):
        alert = client.post("/measurements", headers=finca_headers, json=reading("pond-004", CRITICAL)).json()["alert"]
        assert alert["occurrences"] == expected
    assert len(client.get("/alerts/pond-004", headers=finca_headers).json()) == 1
    resolved = client.patch(f"/alerts/{alert['id']}/resolve", headers=finca_headers).json()
    assert resolved["resolved_by"] == "user-finca" and resolved["resolved_at"]


def test_deleting_a_pond_leaves_nothing_behind(client, admin_headers):
    client.post("/admin/users/user-tecnico/pond-assignments", headers=admin_headers, json={"pond_id": "pond-003"})
    assert client.delete("/ponds/pond-003", headers=admin_headers).status_code == 200
    assert all(item["pond_id"] != "pond-003" for item in client.get("/alerts", headers=admin_headers).json())
    assert all(item["pond_id"] != "pond-003" for item in client.get("/devices", headers=admin_headers).json())
    user = client.get("/admin/users/user-tecnico", headers=admin_headers).json()
    assert user["pond_assignments"] == []


def test_assigning_a_pond_that_does_not_exist(client, admin_headers):
    path = "/admin/users/user-tecnico/pond-assignments"
    assert client.post(path, headers=admin_headers, json={"pond_id": "nada"}).status_code == 404


def test_demo_data_is_the_same_on_every_start():
    def numbers():
        return [
            (row["ph"], row["oxygen"], row["score"])
            for data in demo_store.USER_DATA.values() for rows in data["measurements"].values() for row in rows
        ]

    first = numbers()
    demo_store.USER_DATA.clear()
    demo_store.seed_demo_data()
    assert numbers() == first


# ── Limites de intentos ──────────────────────────────────────────────────────

def bad_login(client, ip="", email="admin@aquaguardian.com"):
    headers = {"CF-Connecting-IP": ip} if ip else {}
    return client.post("/auth/login", json={"email": email, "password": "no-es-esta"}, headers=headers).status_code


def test_people_behind_the_proxy_do_not_share_the_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "client_ip_header", "CF-Connecting-IP")
    for _ in range(rate_limit.login_by_client.limit):
        assert bad_login(client, "203.0.113.1") == 401
    assert bad_login(client, "203.0.113.1") == 429
    assert bad_login(client, "203.0.113.2") == 401


def test_proxy_header_is_ignored_unless_configured(client):
    for number in range(rate_limit.login_by_client.limit):
        assert bad_login(client, f"203.0.113.{number}") == 401
    assert bad_login(client, "203.0.113.200") == 429


def test_guessing_the_current_password_is_limited(client, finca_headers):
    payload = {"current_password": "no-es-esta", "new_password": "otra-clave-larga"}
    codes = [
        client.post("/auth/change-password", headers=finca_headers, json=payload).status_code
        for _ in range(rate_limit.login_by_client.limit + 1)
    ]
    assert codes[-2:] == [400, 429]


def test_registrations_from_one_place_are_limited(client):
    codes = [register(client, email=f"a{i}@example.com").status_code for i in range(rate_limit.registration_by_client.limit + 1)]
    assert codes[0] == 201 and codes[-1] == 429
