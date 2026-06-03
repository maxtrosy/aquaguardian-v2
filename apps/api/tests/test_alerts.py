def test_alerts_do_not_mix_users(client, admin_headers, finca_headers):
    admin_alerts = client.get("/alerts", headers=admin_headers).json()
    finca_alerts = client.get("/alerts", headers=finca_headers).json()
    assert {item["pond_id"] for item in admin_alerts} == {"pond-002", "pond-003"}
    assert {item["pond_id"] for item in finca_alerts} == {"finca-pond-002"}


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
