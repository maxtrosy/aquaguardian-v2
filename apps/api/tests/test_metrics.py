"""Tests for /metrics/simple and the metrics counter."""


def test_metrics_returns_200(client):
    assert client.get("/metrics/simple").status_code == 200


def test_metrics_shape(client):
    data = client.get("/metrics/simple").json()
    assert "uptime_seconds" in data
    assert "requests_total" in data
    assert "requests_by_status" in data
    assert "started_at" in data
    assert "environment" in data


def test_metrics_requests_total_increments(client):
    before = client.get("/metrics/simple").json()["requests_total"]
    client.get("/health")
    client.get("/version")
    after = client.get("/metrics/simple").json()["requests_total"]
    # at least 2 extra requests recorded (health + version), plus the metrics calls
    assert after > before


def test_metrics_by_status_has_expected_keys(client):
    data = client.get("/metrics/simple").json()
    by_status = data["requests_by_status"]
    assert "2xx" in by_status
    assert "4xx" in by_status
    assert "5xx" in by_status


def test_metrics_uptime_is_non_negative(client):
    data = client.get("/metrics/simple").json()
    assert data["uptime_seconds"] >= 0


def test_metrics_does_not_expose_secrets(client):
    text = client.get("/metrics/simple").text
    assert "DATABASE_URL" not in text
    assert "password" not in text.lower()
    assert "JWT_SECRET" not in text
