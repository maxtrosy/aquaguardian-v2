"""
Preprocessing utilities for the AquaGuardian ML pipeline.
"""
from typing import Any, Dict, List

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

try:
    import joblib
    JOBLIB_AVAILABLE = True
except ImportError:
    JOBLIB_AVAILABLE = False


FEATURE_NAMES: List[str] = [
    "temperature",
    "ph",
    "oxygen",
    "turbidity",
    "nitrite",
    "ammonia",
]

REQUIRED_FEATURES = {"temperature", "ph", "turbidity"}
OPTIONAL_FEATURES = {"nitrite": 0.0, "ammonia": 0.0}


def get_feature_names() -> List[str]:
    """Return the ordered list of feature names used by the model."""
    return list(FEATURE_NAMES)


def validate_features(measurement: Dict[str, Any]) -> None:
    """
    Raise ValueError if required features are missing.
    oxygen OR dissolved_oxygen must be present.
    """
    missing = [f for f in REQUIRED_FEATURES if measurement.get(f) is None]
    if missing:
        raise ValueError(f"Missing required features: {missing}")

    has_oxygen = measurement.get("oxygen") is not None
    has_dissolved = measurement.get("dissolved_oxygen") is not None
    if not has_oxygen and not has_dissolved:
        raise ValueError("Missing required feature: oxygen (or dissolved_oxygen)")


def measurement_to_vector(measurement: Dict[str, Any]):
    """
    Convert a measurement dict to a numpy array in FEATURE_NAMES order.
    Accepts oxygen or dissolved_oxygen as alias.
    Returns shape (6,).
    """
    if not NUMPY_AVAILABLE:
        raise RuntimeError("numpy is not available")

    validate_features(measurement)

    oxygen = measurement.get("oxygen")
    if oxygen is None:
        oxygen = measurement.get("dissolved_oxygen")

    vector = np.array([
        float(measurement["temperature"]),
        float(measurement["ph"]),
        float(oxygen),
        float(measurement["turbidity"]),
        float(measurement.get("nitrite") or 0.0),
        float(measurement.get("ammonia") or 0.0),
    ], dtype=np.float32)

    return vector


def load_scaler(path: str):
    """Load a joblib-serialized StandardScaler from disk."""
    if not JOBLIB_AVAILABLE:
        raise RuntimeError("joblib is not available")
    return joblib.load(path)


def scale_features(vector, scaler):
    """
    Scale a (6,) numpy array using a fitted scaler.
    Returns a (1, 6) array ready for the model.
    """
    if not NUMPY_AVAILABLE:
        raise RuntimeError("numpy is not available")
    return scaler.transform(vector.reshape(1, -1)).astype("float32")
