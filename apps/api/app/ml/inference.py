"""
AnomalyInferenceEngine: loads PyTorch autoencoder artifacts and runs inference.
Falls back gracefully if torch, numpy, or artifacts are unavailable.
"""
import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger("app.ml.inference")

_DEFAULT_ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")

# ── Optional heavy imports ────────────────────────────────────────────────────

try:
    import torch
    _TORCH_AVAILABLE = True
except ImportError:
    _TORCH_AVAILABLE = False

try:
    import numpy as np
    _NUMPY_AVAILABLE = True
except ImportError:
    _NUMPY_AVAILABLE = False

try:
    import joblib
    _JOBLIB_AVAILABLE = True
except ImportError:
    _JOBLIB_AVAILABLE = False


# ── Engine ────────────────────────────────────────────────────────────────────

class AnomalyInferenceEngine:
    """
    PyTorch autoencoder anomaly inference engine.

    Designed for graceful degradation:
    - If torch/numpy/joblib are missing → is_available() returns False.
    - If artifact files are missing → is_available() returns False.
    - If any runtime error occurs in predict() → caller should catch and fallback.
    """

    MODEL_VERSION = "pytorch-ae-v1"
    ENGINE_NAME = "pytorch-autoencoder"

    def __init__(self, artifacts_dir: Optional[str] = None):
        self._artifacts_dir = artifacts_dir or _DEFAULT_ARTIFACTS_DIR
        self._model = None
        self._scaler = None
        self._metadata: Dict[str, Any] = {}
        self._metrics: Dict[str, Any] = {}
        self._threshold: float = 0.0
        self._ready = False

        self._try_load()

    # ── Loading ───────────────────────────────────────────────────────────────

    def _try_load(self) -> None:
        if not (_TORCH_AVAILABLE and _NUMPY_AVAILABLE and _JOBLIB_AVAILABLE):
            logger.info("PyTorch/numpy/joblib not available – using rules fallback")
            return

        model_path = os.path.join(self._artifacts_dir, "autoencoder.pt")
        scaler_path = os.path.join(self._artifacts_dir, "scaler.joblib")
        metadata_path = os.path.join(self._artifacts_dir, "metadata.json")
        metrics_path = os.path.join(self._artifacts_dir, "metrics.json")

        for path in (model_path, scaler_path, metadata_path, metrics_path):
            if not os.path.exists(path):
                logger.info("Artifact not found: %s – using rules fallback", path)
                return

        try:
            from app.ml.model import WaterQualityAutoencoder
            model = WaterQualityAutoencoder()
            state = torch.load(model_path, map_location="cpu", weights_only=True)
            model.load_state_dict(state)
            model.eval()
            self._model = model

            self._scaler = joblib.load(scaler_path)

            with open(metadata_path) as f:
                self._metadata = json.load(f)
            with open(metrics_path) as f:
                self._metrics = json.load(f)

            self._threshold = float(self._metrics.get("threshold", 0.05))
            self._ready = True
            logger.info("PyTorch autoencoder loaded – threshold=%.6f", self._threshold)

        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load PyTorch model: %s – using rules fallback", exc)
            self._ready = False

    # ── Public API ────────────────────────────────────────────────────────────

    def is_available(self) -> bool:
        return self._ready

    def metadata(self) -> Dict[str, Any]:
        if self._metadata:
            return dict(self._metadata)
        return {
            "model_name": "AquaGuardian Anomaly Engine",
            "model_version": self.MODEL_VERSION,
            "framework": "PyTorch",
            "features": ["temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia"],
            "threshold_strategy": "p95_reconstruction_error",
            "input_dim": 6,
            "latent_dim": 3,
            "status": "artifacts_not_loaded",
        }

    def predict(self, measurement: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run inference and return a result dict compatible with anomaly_service contract.
        Raises RuntimeError if engine is not available (caller should catch).
        """
        if not self._ready:
            raise RuntimeError("PyTorch engine not available")

        from app.ml.preprocessing import measurement_to_vector, scale_features

        vector = measurement_to_vector(measurement)
        scaled = scale_features(vector, self._scaler)  # (1, 6) float32

        tensor = torch.tensor(scaled, dtype=torch.float32)
        error = self._model.reconstruction_error(tensor).item()

        threshold = self._threshold
        is_anomaly = error > threshold

        # Severity tiers
        if not is_anomaly:
            severity = "normal"
            status = "normal"
        elif error <= threshold * 1.5:
            severity = "low"
            status = "warning"
        elif error <= threshold * 2.5:
            severity = "medium"
            status = "warning"
        else:
            severity = "high"
            status = "critical"

        messages, recommendations = _build_messages(measurement, is_anomaly, severity)

        return {
            "score": round(error, 6),
            "anomaly_score": round(error, 6),
            "threshold": round(threshold, 6),
            "is_anomaly": is_anomaly,
            "severity": severity,
            "status": status,
            "messages": messages,
            "recommendations": recommendations,
            "model_version": self.MODEL_VERSION,
            "engine": self.ENGINE_NAME,
        }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _build_messages(
    measurement: Dict[str, Any],
    is_anomaly: bool,
    severity: str,
) -> tuple[List[str], List[str]]:
    messages: List[str] = []
    recommendations: List[str] = []

    oxygen = measurement.get("oxygen") or measurement.get("dissolved_oxygen") or 0.0

    if not is_anomaly:
        messages.append("Parámetros dentro del rango esperado (modelo PyTorch)")
        recommendations.append("Continuar monitoreo regular.")
        return messages, recommendations

    # Hint at the likely causes based on raw values
    if float(measurement.get("ph", 7)) < 6.5:
        messages.append("pH bajo detectado")
        recommendations.append("Verificar acidez del agua y corregir gradualmente.")
    if float(measurement.get("ph", 7)) > 8.5:
        messages.append("pH alto detectado")
        recommendations.append("Revisar alcalinidad y evitar cambios bruscos de agua.")
    if float(oxygen) < 4.0:
        messages.append("Oxígeno disuelto bajo")
        recommendations.append("Activar aireadores y reducir alimentación temporalmente.")
    if float(measurement.get("temperature", 27)) > 32.0:
        messages.append("Temperatura alta")
        recommendations.append("Aumentar monitoreo y revisar exposición solar.")
    if float(measurement.get("turbidity", 0)) > 50.0:
        messages.append("Turbidez alta")
        recommendations.append("Revisar sólidos suspendidos y filtros.")
    if float(measurement.get("ammonia", 0)) > 0.5:
        messages.append("Amonio elevado")
        recommendations.append("Suspender alimentación y revisar filtración biológica.")
    if float(measurement.get("nitrite", 0)) > 0.5:
        messages.append("Nitritos elevados")
        recommendations.append("Revisar ciclo biológico y calidad del biofiltro.")

    if not messages:
        messages.append(f"Anomalía detectada por reconstrucción (severidad: {severity})")
        recommendations.append("Inspeccionar parámetros del estanque manualmente.")

    return messages, recommendations


# ── Singleton ─────────────────────────────────────────────────────────────────

_engine: Optional[AnomalyInferenceEngine] = None


def get_engine(artifacts_dir: Optional[str] = None) -> AnomalyInferenceEngine:
    """Return (and cache) the global inference engine instance."""
    global _engine
    if _engine is None:
        _engine = AnomalyInferenceEngine(artifacts_dir=artifacts_dir)
    return _engine
