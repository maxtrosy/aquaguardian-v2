"""
evaluate.py  (evaluate_autoencoder.py)
--------------------------------------
Evaluates the trained autoencoder against the synthetic dataset.

Usage:
    python ml/evaluate.py

Requires artifacts to exist (run train.py first).
"""

import json
import os
import sys

import numpy as np
import pandas as pd

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_API_ROOT  = os.path.join(_REPO_ROOT, "apps", "api")
if _API_ROOT not in sys.path:
    sys.path.insert(0, _API_ROOT)

import torch
import joblib

from app.ml.model import WaterQualityAutoencoder

DATA_FILE     = os.path.join(os.path.dirname(__file__), "data", "synthetic_water_quality.csv")
ARTIFACTS_DIR = os.path.join(_API_ROOT, "app", "ml", "artifacts")
FEATURES      = ["temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia"]


def main():
    # Load artifacts
    model_path   = os.path.join(ARTIFACTS_DIR, "autoencoder.pt")
    scaler_path  = os.path.join(ARTIFACTS_DIR, "scaler.joblib")
    metrics_path = os.path.join(ARTIFACTS_DIR, "metrics.json")

    for p in (model_path, scaler_path, metrics_path):
        if not os.path.exists(p):
            print(f"[ERROR] Missing artifact: {p}")
            print("Run: python ml/train.py")
            sys.exit(1)

    model = WaterQualityAutoencoder()
    model.load_state_dict(torch.load(model_path, map_location="cpu", weights_only=True))
    model.eval()

    scaler = joblib.load(scaler_path)
    with open(metrics_path) as f:
        metrics = json.load(f)
    threshold = metrics["threshold"]

    # Load dataset
    df = pd.read_csv(DATA_FILE)
    X_all = scaler.transform(df[FEATURES].values).astype(np.float32)
    y_all = df["label"].values

    with torch.no_grad():
        errors = model.reconstruction_error(torch.tensor(X_all)).numpy()

    predictions = (errors > threshold).astype(int)

    # Metrics
    tp = int(((predictions == 1) & (y_all == 1)).sum())
    tn = int(((predictions == 0) & (y_all == 0)).sum())
    fp = int(((predictions == 1) & (y_all == 0)).sum())
    fn = int(((predictions == 0) & (y_all == 1)).sum())

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    accuracy  = (tp + tn) / len(y_all)

    print(f"\nEvaluation — threshold: {threshold:.6f}")
    print(f"  Accuracy : {accuracy:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall   : {recall:.4f}")
    print(f"  F1       : {f1:.4f}")
    print(f"\nConfusion Matrix:")
    print(f"  TP={tp}  FP={fp}")
    print(f"  FN={fn}  TN={tn}")

    # Error distribution
    normal_errors  = errors[y_all == 0]
    anomaly_errors = errors[y_all == 1]
    print(f"\nReconstruction error (normal)  mean={normal_errors.mean():.6f}  std={normal_errors.std():.6f}")
    print(f"Reconstruction error (anomaly) mean={anomaly_errors.mean():.6f}  std={anomaly_errors.std():.6f}")


if __name__ == "__main__":
    main()
