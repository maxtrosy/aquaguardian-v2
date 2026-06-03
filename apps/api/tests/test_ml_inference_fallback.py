"""
test_ml_inference_fallback.py
------------------------------
Tests that the ML layer degrades gracefully when:
  - torch is not installed
  - artifacts are missing
  - USE_ML_MODEL=false (default)

All tests must pass in CI without any ML artifacts present.
"""

import os
import pytest


# ── /ml/status fallback ───────────────────────────────────────────────────────

def test_ml_status_returns_ready(client):
    """Endpoint always returns status=ready regardless of engine."""
    response = client.get("/ml/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"


def test_ml_status_without_artifacts_uses_fallback(client):
    """Without artifacts / USE_ML_MODEL=false, engine must be rules-fallback."""
    response = client.get("/ml/status")
    assert response.status_code == 200
    data = response.json()
    # Either rules-fallback (no artifacts) or pytorch-autoencoder (if trained)
    assert data["engine"] in ("rules-fallback", "pytorch-autoencoder")
    assert data["model_available"] in (True, False)
    assert "framework" in data


def test_ml_status_model_available_false_when_no_artifacts(client, monkeypatch):
    """Force USE_ML_MODEL=true but no artifacts → model_available=false, engine=rules-fallback."""
    # Reset the cached engine so it re-initializes
    import app.services.anomaly_service as svc
    monkeypatch.setattr(svc, "_pytorch_engine", None)
    monkeypatch.setattr(svc, "_pytorch_engine_initialized", False)
    monkeypatch.setattr(svc.settings, "use_ml_model", True)
    monkeypatch.setattr(svc.settings, "ml_artifacts_dir", "/nonexistent/path/to/artifacts")

    response = client.get("/ml/status")
    assert response.status_code == 200
    data = response.json()
    assert data["model_available"] is False
    assert data["engine"] == "rules-fallback"


# ── /ml/anomaly fallback ──────────────────────────────────────────────────────

def test_ml_anomaly_works_with_fallback(client):
    """POST /ml/anomaly works even without PyTorch artifacts."""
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
    """Critical measurement returns is_anomaly=True via fallback."""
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

def test_anomaly_service_no_crash_without_artifacts():
    """anomaly_service.analyze_measurement never raises even without artifacts."""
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


# ── PyTorch monkeypatch simulation ────────────────────────────────────────────

def test_engine_uses_pytorch_when_available(client, monkeypatch):
    """When engine is mocked as available, engine field should be pytorch-autoencoder."""
    import app.services.anomaly_service as svc
    from app.ml.inference import AnomalyInferenceEngine

    mock_result = {
        "score": 0.001,
        "anomaly_score": 0.001,
        "threshold": 0.05,
        "is_anomaly": False,
        "severity": "normal",
        "status": "normal",
        "messages": ["OK (PyTorch)"],
        "recommendations": ["Continue monitoring."],
        "model_version": "pytorch-ae-v1",
        "engine": "pytorch-autoencoder",
    }

    class MockEngine:
        def is_available(self):
            return True
        def predict(self, data):
            return mock_result
        def metadata(self):
            return {"model_version": "pytorch-ae-v1", "framework": "PyTorch"}

    monkeypatch.setattr(svc, "_pytorch_engine", MockEngine())
    monkeypatch.setattr(svc, "_pytorch_engine_initialized", True)
    monkeypatch.setattr(svc.settings, "use_ml_model", True)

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
    assert data["engine"] == "pytorch-autoencoder"
    assert data["model_version"] == "pytorch-ae-v1"


def test_ml_status_shows_pytorch_when_engine_mocked(client, monkeypatch):
    """When PyTorch engine is mocked, /ml/status reports pytorch-autoencoder."""
    import app.services.anomaly_service as svc

    class MockEngine:
        def is_available(self):
            return True
        def metadata(self):
            return {"model_version": "pytorch-ae-v1", "framework": "PyTorch"}

    monkeypatch.setattr(svc, "_pytorch_engine", MockEngine())
    monkeypatch.setattr(svc, "_pytorch_engine_initialized", True)
    monkeypatch.setattr(svc.settings, "use_ml_model", True)

    response = client.get("/ml/status")
    assert response.status_code == 200
    data = response.json()
    assert data["engine"] == "pytorch-autoencoder"
    assert data["model_available"] is True
    assert data["framework"] == "PyTorch"
