"""
train.py  (train_autoencoder.py)
---------------------------------
Trains the AquaGuardian PyTorch autoencoder on normal water-quality samples.

Usage:
    python ml/train.py
    python ml/train.py --epochs 100 --batch-size 64

Artifacts written:
    apps/api/app/ml/artifacts/autoencoder.pt
    apps/api/app/ml/artifacts/scaler.joblib
    apps/api/app/ml/artifacts/metadata.json
    apps/api/app/ml/artifacts/metrics.json
"""

import argparse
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
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
import joblib

from app.ml.model import WaterQualityAutoencoder

# ── Paths ─────────────────────────────────────────────────────────────────────

DATA_FILE     = os.path.join(os.path.dirname(__file__), "data", "synthetic_water_quality.csv")
ARTIFACTS_DIR = os.path.join(_API_ROOT, "app", "ml", "artifacts")
FEATURES      = ["temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia"]

# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(description="Train AquaGuardian autoencoder")
    p.add_argument("--epochs",     type=int,   default=80,   help="Training epochs (default: 80)")
    p.add_argument("--batch-size", type=int,   default=64,   help="Batch size (default: 64)")
    p.add_argument("--lr",         type=float, default=1e-3, help="Learning rate (default: 0.001)")
    p.add_argument("--percentile", type=float, default=95.0, help="Threshold percentile (default: 95)")
    return p.parse_args()


# ── Training ──────────────────────────────────────────────────────────────────

def train(epochs: int, batch_size: int, lr: float, percentile: float):
    # Load data
    if not os.path.exists(DATA_FILE):
        print(f"[ERROR] Dataset not found: {DATA_FILE}")
        print("Run: python ml/generate_dataset.py")
        sys.exit(1)

    df = pd.read_csv(DATA_FILE)
    df_normal = df[df["label"] == 0][FEATURES].reset_index(drop=True)
    print(f"Training on {len(df_normal)} normal samples …")

    # Scale
    scaler = StandardScaler()
    X = scaler.fit_transform(df_normal.values).astype(np.float32)

    # Dataset / DataLoader
    dataset = torch.utils.data.TensorDataset(torch.tensor(X))
    loader  = torch.utils.data.DataLoader(dataset, batch_size=batch_size, shuffle=True)

    # Model
    model     = WaterQualityAutoencoder()
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    # Train
    print(f"Epochs: {epochs} | Batch size: {batch_size} | LR: {lr}")
    final_loss = 0.0
    for epoch in range(1, epochs + 1):
        model.train()
        epoch_loss = 0.0
        for (batch,) in loader:
            optimizer.zero_grad()
            recon = model(batch)
            loss  = criterion(recon, batch)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item() * len(batch)
        epoch_loss /= len(df_normal)
        final_loss  = epoch_loss
        if epoch % 10 == 0 or epoch == 1:
            print(f"  Epoch {epoch:>3}/{epochs}  loss={epoch_loss:.6f}")

    # Compute threshold on normal data
    model.eval()
    with torch.no_grad():
        tensor = torch.tensor(X)
        errors = model.reconstruction_error(tensor).numpy()

    threshold = float(np.percentile(errors, percentile))
    print(f"\nThreshold (p{percentile:.0f}): {threshold:.6f}")
    print(f"Normal error mean: {errors.mean():.6f}  std: {errors.std():.6f}")

    # Save artifacts
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)

    torch.save(model.state_dict(), os.path.join(ARTIFACTS_DIR, "autoencoder.pt"))
    joblib.dump(scaler,            os.path.join(ARTIFACTS_DIR, "scaler.joblib"))

    metadata = {
        "model_name":        "AquaGuardian Anomaly Engine",
        "model_version":     "pytorch-ae-v1",
        "framework":         "PyTorch",
        "features":          FEATURES,
        "threshold_strategy": f"p{percentile:.0f}_reconstruction_error",
        "input_dim":         6,
        "latent_dim":        3,
    }
    metrics = {
        "threshold":          threshold,
        "train_loss":         round(final_loss, 6),
        "normal_error_p95":   round(float(np.percentile(errors, 95)), 6),
        "normal_error_mean":  round(float(errors.mean()), 6),
        "normal_error_std":   round(float(errors.std()),  6),
        "training_samples":   len(df_normal),
        "epochs":             epochs,
        "batch_size":         batch_size,
        "learning_rate":      lr,
    }

    with open(os.path.join(ARTIFACTS_DIR, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)
    with open(os.path.join(ARTIFACTS_DIR, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"\nArtifacts saved to: {ARTIFACTS_DIR}")
    print("  autoencoder.pt")
    print("  scaler.joblib")
    print("  metadata.json")
    print("  metrics.json")
    print("\nTraining complete.")


if __name__ == "__main__":
    args = parse_args()
    train(
        epochs     = args.epochs,
        batch_size = args.batch_size,
        lr         = args.lr,
        percentile = args.percentile,
    )
