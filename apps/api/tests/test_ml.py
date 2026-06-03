def test_ml_status(client):
    response = client.get("/ml/status")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_ml_metadata(client):
    response = client.get("/ml/metadata")
    assert response.status_code == 200
    data = response.json()
    assert "input_features" in data
    assert "output" in data


def test_ml_anomaly_critical(client):
    response = client.post(
        "/ml/anomaly",
        json={"pond_id": "test", "temperature": 34, "ph": 5.7, "oxygen": 2.8, "turbidity": 85, "nitrite": 0.6, "ammonia": 0.7},
    )
    assert response.status_code == 200
    assert response.json()["is_anomaly"] is True


def test_ml_anomaly_normal(client):
    response = client.post(
        "/ml/anomaly",
        json={"pond_id": "test", "temperature": 27, "ph": 7.2, "oxygen": 6.1, "turbidity": 18, "nitrite": 0.05, "ammonia": 0.08},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_anomaly"] is False or data["severity"] == "normal"


def test_ml_anomaly_requires_oxygen(client):
    response = client.post(
        "/ml/anomaly",
        json={"pond_id": "test", "temperature": 27, "ph": 7.2, "turbidity": 18, "nitrite": 0.05, "ammonia": 0.08},
    )
    assert response.status_code == 422
