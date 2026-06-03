def test_get_settings_defaults(client, finca_headers):
    response = client.get("/settings/finca-pond-001", headers=finca_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["pond_id"] == "finca-pond-001"
    assert data["thresholds"]["phMin"] == 6.5


def test_update_settings(client, finca_headers):
    response = client.put(
        "/settings/finca-pond-001",
        headers=finca_headers,
        json={"ph_min": 6.8, "ph_max": 8.2, "oxygen_min": 4.5},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ph_min"] == 6.8
    assert data["ph_max"] == 8.2
    assert data["oxygen_min"] == 4.5


def test_cannot_update_foreign_settings(client, finca_headers):
    response = client.put("/settings/pond-001", headers=finca_headers, json={"ph_min": 6.8})
    assert response.status_code == 404


def test_settings_missing_pond(client, finca_headers):
    response = client.get("/settings/missing-pond", headers=finca_headers)
    assert response.status_code == 404
