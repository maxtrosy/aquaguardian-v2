NORMAL_PAYLOAD = {
    "pond_id": "finca-pond-001",
    "temperature": 27,
    "ph": 7.2,
    "oxygen": 6.1,
    "turbidity": 18,
    "nitrite": 0.05,
    "ammonia": 0.08,
}

CRITICAL_PAYLOAD = {
    "pond_id": "finca-pond-001",
    "temperature": 34,
    "ph": 5.7,
    "oxygen": 2.8,
    "turbidity": 85,
    "nitrite": 0.6,
    "ammonia": 0.7,
}


def test_create_normal_measurement(client, finca_headers):
    response = client.post("/measurements", headers=finca_headers, json=NORMAL_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert set(data.keys()) == {"measurement", "analysis", "alert"}
    assert data["measurement"]["pond_id"] == "finca-pond-001"
    for field in ("score", "threshold", "is_anomaly", "severity", "model_version"):
        assert field in data["analysis"]


def test_create_critical_measurement_creates_alert(client, finca_headers):
    response = client.post("/measurements", headers=finca_headers, json=CRITICAL_PAYLOAD)
    assert response.status_code == 200
    data = response.json()
    assert data["analysis"]["is_anomaly"] is True
    assert data["alert"] is not None
    assert data["alert"]["pond_id"] == "finca-pond-001"


def test_measurement_requires_oxygen(client, finca_headers):
    payload = dict(NORMAL_PAYLOAD)
    payload.pop("oxygen")
    response = client.post("/measurements", headers=finca_headers, json=payload)
    assert response.status_code == 422


def test_measurement_to_missing_pond(client, finca_headers):
    payload = dict(NORMAL_PAYLOAD)
    payload["pond_id"] = "missing-pond"
    response = client.post("/measurements", headers=finca_headers, json=payload)
    assert response.status_code == 404
