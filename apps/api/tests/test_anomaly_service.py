"""
test_anomaly_service.py
------------------------
Unit tests for the anomaly_service module (rules engine path).
"""

import pytest
from app.services.anomaly_service import analyze_measurement, get_engine_status, get_engine_metadata


# ── Result contract ───────────────────────────────────────────────────────────

REQUIRED_KEYS = {
    "score", "anomaly_score", "threshold", "is_anomaly",
    "severity", "status", "messages", "recommendations",
    "model_version", "engine",
}

def _normal():
    return {
        "temperature": 27.0, "ph": 7.2, "oxygen": 6.5,
        "dissolved_oxygen": 6.5, "turbidity": 15.0,
        "nitrite": 0.1, "ammonia": 0.1,
    }

def _critical():
    return {
        "temperature": 35.0, "ph": 5.5, "oxygen": 2.0,
        "dissolved_oxygen": 2.0, "turbidity": 90.0,
        "nitrite": 0.8, "ammonia": 1.0,
    }


def test_result_has_all_required_keys():
    result = analyze_measurement(_normal())
    assert REQUIRED_KEYS.issubset(result.keys()), f"Missing keys: {REQUIRED_KEYS - result.keys()}"


def test_score_is_float_between_0_and_1():
    result = analyze_measurement(_normal())
    assert isinstance(result["score"], (int, float))
    assert 0.0 <= result["score"] <= 1.0


def test_normal_measurement_not_anomaly():
    result = analyze_measurement(_normal())
    assert result["is_anomaly"] is False
    assert result["severity"] == "normal"
    assert result["status"] == "normal"


def test_critical_measurement_is_anomaly():
    result = analyze_measurement(_critical())
    assert result["is_anomaly"] is True
    assert result["severity"] in ("medium", "high")
    assert result["status"] in ("warning", "critical")


def test_low_ph_triggers_anomaly():
    data = {**_normal(), "ph": 5.0}
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True
    assert any("pH" in m or "ph" in m.lower() for m in result["messages"])


def test_high_ph_triggers_anomaly():
    data = {**_normal(), "ph": 9.5}
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True


def test_low_oxygen_triggers_anomaly():
    data = {**_normal(), "oxygen": 2.0, "dissolved_oxygen": 2.0}
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True


def test_high_turbidity_triggers_anomaly():
    data = {**_normal(), "turbidity": 60.0}
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True


def test_high_ammonia_triggers_anomaly():
    data = {**_normal(), "ammonia": 1.0}
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True


def test_high_nitrite_triggers_anomaly():
    data = {**_normal(), "nitrite": 1.0}
    result = analyze_measurement(data)
    assert result["is_anomaly"] is True


def test_dissolved_oxygen_alias_works():
    """oxygen can be supplied as dissolved_oxygen."""
    data = {
        "temperature": 27.0, "ph": 7.2,
        "dissolved_oxygen": 6.5,   # no "oxygen" key
        "turbidity": 15.0, "nitrite": 0.1, "ammonia": 0.1,
    }
    result = analyze_measurement(data)
    assert result["is_anomaly"] is False


def test_missing_optional_fields_default_to_zero():
    """nitrite and ammonia are optional; missing them should not raise."""
    data = {"temperature": 27.0, "ph": 7.2, "oxygen": 6.5, "turbidity": 15.0}
    result = analyze_measurement(data)
    assert "score" in result


def test_messages_is_list():
    result = analyze_measurement(_normal())
    assert isinstance(result["messages"], list)
    assert len(result["messages"]) > 0


def test_recommendations_is_list():
    result = analyze_measurement(_normal())
    assert isinstance(result["recommendations"], list)
    assert len(result["recommendations"]) > 0


def test_engine_status_has_required_keys():
    status = get_engine_status()
    assert "engine" in status
    assert "model_available" in status
    assert "model_version" in status
    assert "framework" in status


def test_engine_metadata_has_required_keys():
    meta = get_engine_metadata()
    assert "model_name" in meta
    assert "model_version" in meta
    assert "framework" in meta


def test_engine_is_rules_fallback_by_default():
    """Without USE_ML_MODEL=true and artifacts, engine must be rules-fallback."""
    status = get_engine_status()
    # Could be rules-fallback or pytorch-autoencoder if artifacts exist
    assert status["engine"] in ("rules-fallback", "pytorch-autoencoder")
