# backend/ml/autoencoder_inference.py

import os
import json
import warnings
import numpy as np

import mindspore as ms
from mindspore import Tensor, load_checkpoint, load_param_into_net
from mindspore import context
from sklearn.preprocessing import StandardScaler

from logger import logger

warnings.filterwarnings("ignore", category=UserWarning)

os.environ["GLOG_v"] = "3"
os.environ["MS_LOG_LEVEL"] = "2"

context.set_context(mode=context.PYNATIVE_MODE)
ms.set_device("CPU")

MODEL_VERSION = "v4"
from .autoencoder_model_v4 import WaterAutoencoderV4 as ModelClass

BASE_DIR = os.path.dirname(os.path.abspath(__file__))   # /app/ml
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))  # ✅ /app (antes te quedaba "/")

# --- Artefactos: elige un dir válido (compat con /ai_model/artifacts) ---
_default_dir = os.path.join(PROJECT_ROOT, "ai_model", "artifacts")
_env_dir = os.getenv("AE_ARTIFACTS_DIR", "").strip() or None
_candidates = [d for d in [_env_dir, _default_dir, "/ai_model/artifacts"] if d]

ARTIFACTS_DIR = next((d for d in _candidates if os.path.exists(d)), _default_dir)
logger.info(f"📦 Autoencoder artifacts dir: {ARTIFACTS_DIR}")

CKPT_PATH = os.path.join(ARTIFACTS_DIR, "autoencoder_v4.ckpt")
SCALER_PATH = os.path.join(ARTIFACTS_DIR, "scaler_v4.npy")
METADATA_PATH = os.path.join(ARTIFACTS_DIR, "metadata_v4.json")
METRICS_PATH = os.path.join(ARTIFACTS_DIR, "metrics_v4.json")

_model = None
_scaler = None
_threshold = None
_metadata = None

_logged_once = False
_call_count = 0


def _load_artifacts():
    global _model, _scaler, _threshold, _metadata

    if _model is not None:
        return

    logger.info("🔄 Cargando Autoencoder v4")
    logger.info(
        f"📁 AE paths | ckpt={CKPT_PATH} exists={os.path.exists(CKPT_PATH)} | "
        f"scaler={SCALER_PATH} exists={os.path.exists(SCALER_PATH)} | "
        f"metrics={METRICS_PATH} exists={os.path.exists(METRICS_PATH)}"
    )

    model = ModelClass()
    params = load_checkpoint(CKPT_PATH)
    load_param_into_net(model, params, strict_load=True)
    model.set_train(False)

    scaler_blob = np.load(SCALER_PATH, allow_pickle=True).item()

    mean = scaler_blob.get("mean", scaler_blob.get("mean_", None))
    scale = scaler_blob.get("scale", scaler_blob.get("scale_", scaler_blob.get("std", None)))
    var = scaler_blob.get("var", scaler_blob.get("var_", None))

    if mean is None:
        raise RuntimeError(f"SCALER inválido: no encontré 'mean'/'mean_' en {SCALER_PATH}")

    mean = np.array(mean, dtype=np.float32)

    if scale is None and var is not None:
        var = np.array(var, dtype=np.float32)
        scale = np.sqrt(np.maximum(var, 1e-12)).astype(np.float32)
    elif scale is not None:
        scale = np.array(scale, dtype=np.float32)
        var = (scale ** 2).astype(np.float32)
    else:
        raise RuntimeError(f"SCALER inválido: no encontré 'scale/scale_/std' ni 'var/var_' en {SCALER_PATH}")

    scale = np.where(scale == 0, 1.0, scale).astype(np.float32)
    var = np.where(var == 0, 1.0, var).astype(np.float32)

    scaler = StandardScaler()
    scaler.mean_ = mean
    scaler.scale_ = scale
    scaler.var_ = var
    scaler.n_features_in_ = int(mean.shape[0])
    scaler.n_samples_seen_ = 1

    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    _model = model
    _scaler = scaler
    _threshold = float(metrics["p95"])
    _metadata = metadata

    logger.info(
        f"✅ Autoencoder v4 listo | input_dim=32 | latent_dim={_metadata.get('latent_dim', 6)} | threshold(p95)={_threshold:.4f}"
    )
    logger.info(
        f"🔎 Scaler stats | mean[min,max]=({float(mean.min()):.4f},{float(mean.max()):.4f}) "
        f"scale[min,max]=({float(scale.min()):.6f},{float(scale.max()):.6f})"
    )


def _as_float_or_none(step: dict, key: str):
    v = step.get(key, None)
    if v is None:
        return None
    try:
        return float(v)
    except Exception:
        return None


def _maybe_fix_units(step: dict) -> dict:
    # Heurística suave para pH (720 -> 7.20)
    ph = _as_float_or_none(step, "ph")
    if ph is not None and ph > 14.0:
        s = dict(step)
        s["ph"] = ph / 100.0
        return s
    return step


def anomaly_score(history_window: list) -> dict:
    """
    Autoencoder v4 – Inferencia de anomalías + extracción de latente
    Requiere ventana EXACTA de 4 pasos.
    """
    global _logged_once, _call_count
    _call_count += 1

    # ✅ Este log es el “confirmador” de que la función sí se está llamando
    if _call_count <= 3:
        logger.info(f"🧪 AE CALLED | len(history_window)={len(history_window)} call={_call_count}")

    _load_artifacts()

    if len(history_window) != 4:
        raise ValueError("Autoencoder v4 requiere ventana EXACTA de 4 pasos temporales")

    names = ["temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia", "hour_sin", "hour_cos"]

    # ✅ Defaults seguros: media del scaler (evita turbidity=20 “inventado”, etc.)
    base = _scaler.mean_.reshape(4, 8).astype(np.float32).copy()

    for i, raw_step in enumerate(history_window):
        step = _maybe_fix_units(raw_step)
        for j, k in enumerate(names):
            v = _as_float_or_none(step, k)
            if v is not None:
                base[i, j] = np.float32(v)

    x = base.reshape(1, -1).astype(np.float32)

    x_scaled = _scaler.transform(x).astype(np.float32)
    x_tensor = Tensor(x_scaled, ms.float32)

    z = _model.encode(x_tensor)
    x_hat = _model(x_tensor)

    z_np = z.asnumpy().flatten().tolist()
    x_hat_np = x_hat.asnumpy().astype(np.float32)

    if x_hat_np.shape != x_scaled.shape:
        try:
            x_hat_np = x_hat_np.reshape(x_scaled.shape)
        except Exception:
            raise RuntimeError(f"Decoder devolvió shape {x_hat_np.shape}, esperaba {x_scaled.shape}")

    diff2 = (x_scaled - x_hat_np) ** 2
    error = float(np.mean(diff2))
    is_anomaly = error > _threshold

    x_scaled_absmax = float(np.max(np.abs(x_scaled)))
    suspicious_scale = x_scaled_absmax > 10.0

    # top 3 variables que más aportan al error
    err_vec = diff2.reshape(4, 8)
    per_feature = err_vec.mean(axis=0)
    top = sorted(zip(names, per_feature.tolist()), key=lambda t: t[1], reverse=True)[:3]

    if (not _logged_once) or suspicious_scale:
        _logged_once = True
        logger.info(
            "🧪 AE DEBUG | "
            f"x[min,max]=({float(x.min()):.4f},{float(x.max()):.4f}) "
            f"x_scaled_absmax={x_scaled_absmax:.2f} "
            f"mse={error:.6f} thr={_threshold:.6f} "
            f"suspicious_scale={suspicious_scale} "
            f"top_err={top}"
        )

    return {
        "score": error,
        "threshold": _threshold,
        "is_anomaly": is_anomaly,
        "latent": z_np,
        "model_version": "autoencoder_v4",
        "latent_dim": len(z_np),
    }
