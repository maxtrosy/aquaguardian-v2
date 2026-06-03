def pond_ids(response):
    return [item["pond_id"] for item in response.json()]


def test_list_ponds_by_user(client, admin_headers, finca_headers, tecnico_headers):
    assert pond_ids(client.get("/ponds", headers=admin_headers)) == ["pond-001", "pond-002", "pond-003"]
    assert pond_ids(client.get("/ponds", headers=finca_headers)) == ["finca-pond-001", "finca-pond-002"]
    assert pond_ids(client.get("/ponds", headers=tecnico_headers)) == ["tech-pond-001"]


def test_cannot_get_foreign_pond(client, finca_headers):
    response = client.get("/ponds/pond-001", headers=finca_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Pond not found"


def test_pond_status_fields(client, admin_headers):
    response = client.get("/ponds/pond-001/status", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    for field in ("id", "pond_id", "oxygen", "dissolved_oxygen", "score", "anomaly_score", "timestamp", "created_at", "status", "severity"):
        assert field in data


def test_pond_history(client, finca_headers):
    response = client.get("/ponds/finca-pond-001/history", headers=finca_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert response.json()
