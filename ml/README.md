# AquaGuardian ML — Training Scripts

Scripts for generating synthetic data and training the PyTorch autoencoder.

## Requirements

```bash
pip install torch numpy pandas scikit-learn joblib
```

## Quick Start

```bash
# 1. Generate synthetic dataset
python ml/generate_dataset.py

# 2. Train the autoencoder
python ml/train.py

# 3. Evaluate against the full dataset
python ml/evaluate.py
```

## Files

| File                  | Description                                  |
|-----------------------|----------------------------------------------|
| `generate_dataset.py` | Generates `ml/data/synthetic_water_quality.csv` |
| `train.py`            | Trains autoencoder, saves artifacts          |
| `evaluate.py`         | Evaluates model accuracy on full dataset     |
| `data/`               | Dataset directory (CSV output)               |
| `artifacts/`          | (empty) local copy of model artifacts        |

Trained artifacts are saved to `apps/api/app/ml/artifacts/`.

## train.py Options

```
--epochs N       Training epochs (default: 80)
--batch-size N   Batch size (default: 64)
--lr FLOAT       Learning rate (default: 0.001)
--percentile N   Threshold percentile on normal errors (default: 95)
```

## Dataset

- 5 000 normal rows (temperature 24–30, pH 6.8–7.8, oxygen 5.5–8.0, etc.)
- 1 000 anomaly rows (low pH, high pH, low O2, high turbidity, high NH3/NO2, extreme temp, combined)
- Saved to `ml/data/synthetic_water_quality.csv`

See `docs/MODEL.md` for full documentation.
