"""
generate_dataset.py
-------------------
Generates a synthetic water quality dataset for training the AquaGuardian autoencoder.

Normal ranges:
  temperature  24–30 °C
  ph           6.8–7.8
  oxygen       5.5–8.0 mg/L
  turbidity    5–30 NTU
  nitrite      0.0–0.25 mg/L
  ammonia      0.0–0.25 mg/L

Anomaly patterns:
  - Low pH / High pH
  - Low oxygen
  - High turbidity
  - High ammonia / High nitrite
  - Extreme temperature
  - Combined critical

Output: ml/autoencoder/data/synthetic_water_quality.csv
"""

import os

import numpy as np
import pandas as pd

SEED = 42
N_NORMAL = 5000
N_ANOMALIES = 1000

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "synthetic_water_quality.csv")


def generate_normal(n: int, rng: np.random.Generator) -> pd.DataFrame:
    return pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, n),
        "ph":          rng.uniform(6.8, 7.8, n),
        "oxygen":      rng.uniform(5.5, 8.0, n),
        "turbidity":   rng.uniform(5.0, 30.0, n),
        "nitrite":     rng.uniform(0.0, 0.25, n),
        "ammonia":     rng.uniform(0.0, 0.25, n),
        "label":       0,
    })


def generate_anomalies(n: int, rng: np.random.Generator) -> pd.DataFrame:
    chunk = n // 7
    extra = n - chunk * 7
    frames = []

    # 1. Low pH
    frames.append(pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, chunk),
        "ph":          rng.uniform(4.0, 6.4, chunk),
        "oxygen":      rng.uniform(5.5, 8.0, chunk),
        "turbidity":   rng.uniform(5.0, 30.0, chunk),
        "nitrite":     rng.uniform(0.0, 0.25, chunk),
        "ammonia":     rng.uniform(0.0, 0.25, chunk),
        "label":       1,
    }))
    # 2. High pH
    frames.append(pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, chunk),
        "ph":          rng.uniform(8.6, 10.0, chunk),
        "oxygen":      rng.uniform(5.5, 8.0, chunk),
        "turbidity":   rng.uniform(5.0, 30.0, chunk),
        "nitrite":     rng.uniform(0.0, 0.25, chunk),
        "ammonia":     rng.uniform(0.0, 0.25, chunk),
        "label":       1,
    }))
    # 3. Low oxygen
    frames.append(pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, chunk),
        "ph":          rng.uniform(6.8, 7.8, chunk),
        "oxygen":      rng.uniform(0.5, 3.9, chunk),
        "turbidity":   rng.uniform(5.0, 30.0, chunk),
        "nitrite":     rng.uniform(0.0, 0.25, chunk),
        "ammonia":     rng.uniform(0.0, 0.25, chunk),
        "label":       1,
    }))
    # 4. High turbidity
    frames.append(pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, chunk),
        "ph":          rng.uniform(6.8, 7.8, chunk),
        "oxygen":      rng.uniform(5.5, 8.0, chunk),
        "turbidity":   rng.uniform(51.0, 200.0, chunk),
        "nitrite":     rng.uniform(0.0, 0.25, chunk),
        "ammonia":     rng.uniform(0.0, 0.25, chunk),
        "label":       1,
    }))
    # 5. High ammonia
    frames.append(pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, chunk),
        "ph":          rng.uniform(6.8, 7.8, chunk),
        "oxygen":      rng.uniform(5.5, 8.0, chunk),
        "turbidity":   rng.uniform(5.0, 30.0, chunk),
        "nitrite":     rng.uniform(0.0, 0.25, chunk),
        "ammonia":     rng.uniform(0.6, 3.0, chunk),
        "label":       1,
    }))
    # 6. High nitrite
    frames.append(pd.DataFrame({
        "temperature": rng.uniform(24.0, 30.0, chunk),
        "ph":          rng.uniform(6.8, 7.8, chunk),
        "oxygen":      rng.uniform(5.5, 8.0, chunk),
        "turbidity":   rng.uniform(5.0, 30.0, chunk),
        "nitrite":     rng.uniform(0.6, 3.0, chunk),
        "ammonia":     rng.uniform(0.0, 0.25, chunk),
        "label":       1,
    }))
    # 7. Extreme temperature
    low_temp  = rng.uniform(5.0, 19.9, chunk // 2)
    high_temp = rng.uniform(33.0, 40.0, chunk - chunk // 2)
    extreme_temp = np.concatenate([low_temp, high_temp])
    frames.append(pd.DataFrame({
        "temperature": extreme_temp,
        "ph":          rng.uniform(6.8, 7.8, chunk),
        "oxygen":      rng.uniform(5.5, 8.0, chunk),
        "turbidity":   rng.uniform(5.0, 30.0, chunk),
        "nitrite":     rng.uniform(0.0, 0.25, chunk),
        "ammonia":     rng.uniform(0.0, 0.25, chunk),
        "label":       1,
    }))
    # Extra: combined critical
    if extra > 0:
        frames.append(pd.DataFrame({
            "temperature": rng.uniform(33.0, 40.0, extra),
            "ph":          rng.uniform(4.0, 6.0, extra),
            "oxygen":      rng.uniform(0.5, 3.0, extra),
            "turbidity":   rng.uniform(60.0, 200.0, extra),
            "nitrite":     rng.uniform(0.6, 3.0, extra),
            "ammonia":     rng.uniform(0.6, 3.0, extra),
            "label":       1,
        }))

    return pd.concat(frames, ignore_index=True)


def main():
    rng = np.random.default_rng(SEED)

    print("Generating normal samples …")
    df_normal = generate_normal(N_NORMAL, rng)

    print("Generating anomaly samples …")
    df_anomaly = generate_anomalies(N_ANOMALIES, rng)

    df = pd.concat([df_normal, df_anomaly], ignore_index=True)
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print(f"\nDataset saved → {OUTPUT_FILE}")
    print(f"Total rows       : {len(df)}")
    print(f"Normal  (label=0): {(df['label'] == 0).sum()}")
    print(f"Anomaly (label=1): {(df['label'] == 1).sum()}")
    print("\nNormal stats:")
    print(df[df["label"] == 0].drop(columns="label").describe().round(3))


if __name__ == "__main__":
    main()
