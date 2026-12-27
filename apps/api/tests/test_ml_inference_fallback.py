"""
test_ml_inference_fallback.py
------------------------------
The API with USE_ML_MODEL=false, which is how it runs by default: only the limits decide.
What changes with the forecast is in test_forecast.py.
"""


# ── /ml/status fallback ───────────────────────────────────────────────────────

def test_ml_status_returns_ready(client):
    """Endpoint always returns status=ready regardless of engine."""
    response = client.get("/ml/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"


def test_ml_status_uses_only_the_limits_by_default(client):
    """USE_ML_MODEL=false: the limits are the only engine."""
    data = client.get("/ml/status").json()
    assert data["engine"] == "rules-fallback"
    assert data["model_available"] is False
    assert data["framework"] == "rules"


# ── /ml/anomaly fallback ──────────────────────────────────────────────────────

def test_ml_anomaly_works_with_fallback(client):
    """POST /ml/anomaly works without the forecast."""
    response = client.post(
        "/ml/anomaly",
        json={
            "pond_id": "test",
            "temperature": 27,
            "ph": 7.2,
            "oxygen": 6.1,
            "turbidity": 18,
            "nitrite": 0.05,
            "ammonia": 0.08,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_anomaly"] is False
    assert "engine" in data
    assert "score" in data
    assert "threshold" in data


def test_ml_anomaly_critical_fallback(client):
    """Critical measurement returns is_anomaly=True with the limits alone."""
    response = client.post(
        "/ml/anomaly",
        json={
            "pond_id": "test",
            "temperature": 34,
            "ph": 5.7,
            "oxygen": 2.8,
            "turbidity": 85,
            "nitrite": 0.6,
            "ammonia": 0.7,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_anomaly"] is True
    assert data["severity"] in ("medium", "high")


# ── anomaly_service isolation ─────────────────────────────────────────────────

def test_anomaly_service_works_without_the_forecast():
    """anomaly_service.analyze_measurement works without the forecast."""
    import app.services.anomaly_service as svc

    data = {
        "temperature": 27.0,
        "ph": 7.2,
        "oxygen": 6.1,
        "dissolved_oxygen": 6.1,
        "turbidity": 18.0,
        "nitrite": 0.05,
        "ammonia": 0.08,
    }
    result = svc.analyze_measurement(data)
    assert "score" in result
    assert "is_anomaly" in result
    assert "engine" in result


def test_anomaly_service_critical_creates_anomaly():
    """Rules engine flags a critical measurement correctly."""
    from app.services.anomaly_service import analyze_measurement

    data = {
        "temperature": 35.0,
        "ph": 5.5,
        "oxygen": 2.0,
        "dissolved_oxygen": 2.0,
        "turbidity": 90.0,
        "nitrite": 0.8,
        "ammonia": 1.0,
    }
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True
    assert result["severity"] in ("medium", "high")
    assert result["engine"] == "rules-fallback"


def test_anomaly_service_normal_not_anomaly():
    """Rules engine does not flag normal water quality."""
    from app.services.anomaly_service import analyze_measurement

    data = {
        "temperature": 27.0,
        "ph": 7.2,
        "oxygen": 6.5,
        "dissolved_oxygen": 6.5,
        "turbidity": 15.0,
        "nitrite": 0.1,
        "ammonia": 0.1,
    }
    result = analyze_measurement(data)
    assert result["is_anomaly"] is False
    assert result["severity"] == "normal"
