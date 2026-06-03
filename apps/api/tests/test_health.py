def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    for field in ("status", "service", "version", "environment", "storage", "database_enabled", "timestamp"):
        assert field in data
    assert data["status"] == "ok"
    assert data["storage"] == "in-memory"
    assert data["database_enabled"] is False


def test_version(client):
    response = client.get("/version")
    assert response.status_code == 200
    data = response.json()
    for field in ("name", "version", "model_version", "storage", "database_enabled"):
        assert field in data
    assert data["storage"] == "in-memory"
