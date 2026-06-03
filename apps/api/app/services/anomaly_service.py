"""
anomaly_service.py
------------------
Hybrid anomaly detection service.

Priority:
  1. PyTorch autoencoder (if USE_ML_MODEL=true and artifacts exist)
  2. Rule-based engine (fallback, always available)

Public API:
  analyze_measurement(data: dict) -> dict
"""

import logging
from typing import Any, Dict, List, Optional

from app.core.config import settings

logger = logging.getLogger("app.services.anomaly_service")

# ── Rules fallback constants ───────────────────────────────────────────────────

RULES_THRESHOLD = 0.4
RULES_ENGINE    = "rules-fallback"
RULES_VERSION   = "rules-mvp-v1"

# Hardcoded fallback thresholds — used when no effective settings are provided.
DEFAULT_RULE_THRESHOLDS = {
    "ph_min": 6.5,
    "ph_max": 8.5,
    "temperature_min": 20.0,
    "temperature_max": 32.0,
    "oxygen_min": 4.0,
    "turbidity_max": 50.0,
    "ammonia_max": 0.5,
    "nitrite_max": 0.5,
}


def _threshold(thresholds: Dict[str, Any], key: str) -> float:
    """Read an effective threshold, falling back to the hardcoded default."""
    if thresholds:
        value = thresholds.get(key)
        if value is not None:
            return float(value)
    return float(DEFAULT_RULE_THRESHOLDS[key])


# ── PyTorch engine (lazy singleton) ───────────────────────────────────────────

_pytorch_engine = None
_pytorch_engine_initialized = False


def _get_pytorch_engine():
    """Lazy-load and cache the PyTorch inference engine."""
    global _pytorch_engine, _pytorch_engine_initialized
    if _pytorch_engine_initialized:
        return _pytorch_engine
    _pytorch_engine_initialized = True

    if not settings.use_ml_model:
        logger.debug("USE_ML_MODEL=false – PyTorch engine disabled")
        return None

    try:
        import os
        from app.ml.inference import AnomalyInferenceEngine

        # Resolve artifacts_dir: absolute or relative to the api root
        artifacts_dir = settings.ml_artifacts_dir
        if not os.path.isabs(artifacts_dir):
            api_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            artifacts_dir = os.path.join(api_root, artifacts_dir)

        engine = AnomalyInferenceEngine(artifacts_dir=artifacts_dir)
        if engine.is_available():
            logger.info("PyTorch autoencoder engine ready – artifacts_dir=%s", artifacts_dir)
        else:
            logger.info("PyTorch engine loaded but artifacts unavailable – using rules fallback")
        _pytorch_engine = engine
    except Exception as exc:  # noqa: BLE001
        logger.warning("Could not initialize PyTorch engine: %s – using rules fallback", exc)
        _pytorch_engine = None

    return _pytorch_engine


# ── Rules engine ──────────────────────────────────────────────────────────────

def _oxygen_value(data: Dict[str, Any]) -> float:
    oxygen = data.get("oxygen")
    if oxygen is not None:
        return float(oxygen)
    dissolved_oxygen = data.get("dissolved_oxygen")
    if dissolved_oxygen is not None:
        return float(dissolved_oxygen)
    return 0.0


def _analyze_with_rules(data: Dict[str, Any], thresholds: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    messages: List[str] = []
    recommendations: List[str] = []
    score = 0.0
    oxygen = _oxygen_value(data)

    if data["ph"] < _threshold(thresholds, "ph_min"):
        messages.append("pH bajo")
        recommendations.append("Verificar acidez del agua y corregir gradualmente.")
        score += 0.30
    if data["ph"] > _threshold(thresholds, "ph_max"):
        messages.append("pH alto")
        recommendations.append("Revisar alcalinidad y evitar cambios bruscos de agua.")
        score += 0.30
    if oxygen < _threshold(thresholds, "oxygen_min"):
        messages.append("Oxigeno disuelto bajo")
        recommendations.append("Activar aireadores y reducir alimentacion temporalmente.")
        score += 0.35
    if data["temperature"] > _threshold(thresholds, "temperature_max"):
        messages.append("Temperatura alta")
        recommendations.append("Aumentar monitoreo y revisar exposicion solar.")
        score += 0.20
    if data["temperature"] < _threshold(thresholds, "temperature_min"):
        messages.append("Temperatura baja")
        recommendations.append("Verificar condiciones ambientales y actividad de los peces.")
        score += 0.10
    if data["turbidity"] > _threshold(thresholds, "turbidity_max"):
        messages.append("Turbidez alta")
        recommendations.append("Revisar solidos suspendidos, filtros y recambio parcial de agua.")
        score += 0.25
    if data.get("ammonia", 0.0) > _threshold(thresholds, "ammonia_max"):
        messages.append("Amonio elevado")
        recommendations.append("Suspender alimentacion y revisar filtracion biologica.")
        score += 0.25
    if data.get("nitrite", 0.0) > _threshold(thresholds, "nitrite_max"):
        messages.append("Nitritos elevados")
        recommendations.append("Revisar ciclo biologico y calidad del biofiltro.")
        score += 0.25

    score = round(min(score, 1.0), 4)

    if score == 0:
        severity = "normal"
        status = "normal"
        is_anomaly = False
        messages.append("Parametros dentro del rango esperado")
        recommendations.append("Continuar monitoreo regular.")
    elif score < 0.40:
        severity = "low"
        status = "warning"
        is_anomaly = True
    elif score < 0.75:
        severity = "medium"
        status = "warning"
        is_anomaly = True
    else:
        severity = "high"
        status = "critical"
        is_anomaly = True

    return {
        "score": score,
        "anomaly_score": score,
        "threshold": RULES_THRESHOLD,
        "is_anomaly": is_anomaly,
        "severity": severity,
        "status": status,
        "messages": messages,
        "recommendations": recommendations,
        "model_version": RULES_VERSION,
        "engine": RULES_ENGINE,
    }


# ── Public API ────────────────────────────────────────────────────────────────

def analyze_measurement(data: Dict[str, Any], thresholds: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Analyze a measurement dict and return anomaly result.

    Tries PyTorch engine first (if enabled), falls back to rules on any failure.
    When ``thresholds`` is provided (effective per-pond/global settings) the rules
    engine uses them; otherwise it falls back to the hardcoded defaults.
    Always returns a dict with keys:
      score, anomaly_score, threshold, is_anomaly, severity, status,
      messages, recommendations, model_version, engine
    """
    engine = _get_pytorch_engine()

    if engine is not None and engine.is_available():
        try:
            result = engine.predict(data)
            # Ensure model_version is set in settings for context
            return result
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "PyTorch engine predict() failed: %s – falling back to rules", exc
            )

    return _analyze_with_rules(data, thresholds)


def get_engine_status() -> Dict[str, Any]:
    """Return current engine status info for /ml/status endpoint."""
    engine = _get_pytorch_engine()

    if engine is not None and engine.is_available():
        meta = engine.metadata()
        return {
            "engine": "pytorch-autoencoder",
            "model_available": True,
            "model_version": meta.get("model_version", "pytorch-ae-v1"),
            "framework": "PyTorch",
            "message": "PyTorch autoencoder engine is active.",
        }

    return {
        "engine": "rules-fallback",
        "model_available": False,
        "model_version": RULES_VERSION,
        "framework": "rules",
        "message": (
            "Rule-based anomaly engine active. "
            "Set USE_ML_MODEL=true and provide artifacts to enable PyTorch."
        ),
    }


def get_engine_metadata() -> Dict[str, Any]:
    """Return model metadata (real if PyTorch, fallback otherwise)."""
    engine = _get_pytorch_engine()

    if engine is not None and engine.is_available():
        return engine.metadata()

    return {
        "model_name": "AquaGuardian Anomaly Engine",
        "model_version": RULES_VERSION,
        "framework": "rules",
        "threshold": RULES_THRESHOLD,
        "features": ["temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia"],
        "input_features": [
            "temperature", "ph", "oxygen", "dissolved_oxygen",
            "turbidity", "nitrite", "ammonia",
        ],
        "output": [
            "score", "anomaly_score", "threshold", "is_anomaly",
            "severity", "status", "messages", "recommendations", "model_version",
        ],
    }
