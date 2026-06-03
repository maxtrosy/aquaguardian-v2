def test_alerts_do_not_mix_users(client, admin_headers, finca_headers):
    admin_alerts = client.get("/alerts", headers=admin_headers).json()
    finca_alerts = client.get("/alerts", headers=finca_headers).json()
    assert {item["pond_id"] for item in admin_alerts} == {"pond-002", "pond-003"}
    assert {item["pond_id"] for item in finca_alerts} == {"pond-005"}


def test_alerts_by_pond_are_scoped(client, admin_headers):
    response = client.get("/alerts/pond-003", headers=admin_headers)
    assert response.status_code == 200
    assert all(item["pond_id"] == "pond-003" for item in response.json())


def test_resolve_alert(client, admin_headers):
    response = client.patch("/alerts/alert-001/resolve", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["resolved"] is True
    assert data["status"] == "resolved"


def test_user_cannot_resolve_foreign_alert(client, finca_headers):
    response = client.patch("/alerts/alert-002/resolve", headers=finca_headers)
    assert response.status_code == 404


def test_resolve_missing_alert(client, admin_headers):
    response = client.patch("/alerts/not-found/resolve", headers=admin_headers)
    assert response.status_code == 404


# ── Phase 13: alerts visibility (user-scoped by default + filters) ───────────

def test_alerts_default_returns_all_accessible(client, admin_headers):
    """No pond selected -> all alerts across accessible ponds."""
    response = client.get("/alerts", headers=admin_headers)
    assert response.status_code == 200
    pond_ids = {item["pond_id"] for item in response.json()}
    assert pond_ids == {"pond-002", "pond-003"}


def test_owner_sees_only_own_pond_alerts(client, finca_headers):
    response = client.get("/alerts", headers=finca_headers)
    assert response.status_code == 200
    assert {item["pond_id"] for item in response.json()} == {"pond-005"}


def test_technician_sees_only_assigned_pond_alerts(client, tecnico_headers):
    response = client.get("/alerts", headers=tecnico_headers)
    assert response.status_code == 200
    assert {item["pond_id"] for item in response.json()} == {"pond-006"}


def test_alerts_filter_by_pond_id_respects_access(client, admin_headers):
    response = client.get("/alerts", headers=admin_headers, params={"pond_id": "pond-002"})
    assert response.status_code == 200
    assert all(item["pond_id"] == "pond-002" for item in response.json())


def test_alerts_filter_foreign_pond_is_blocked(client, finca_headers):
    response = client.get("/alerts", headers=finca_headers, params={"pond_id": "pond-001"})
    assert response.status_code == 404


def test_alerts_filter_by_severity(client, admin_headers):
    response = client.get("/alerts", headers=admin_headers, params={"severity": "high"})
    assert response.status_code == 200
    rows = response.json()
    assert rows and all(item["severity"] == "high" for item in rows)
    assert {item["pond_id"] for item in rows} == {"pond-003"}


def test_alerts_filter_by_resolved(client, admin_headers):
    response = client.get("/alerts", headers=admin_headers, params={"resolved": "false"})
    assert response.status_code == 200
    assert all(item["resolved"] is False for item in response.json())
