"""
train.py
--------
Trains the pond forecaster on simulated ponds and writes the file the API loads.

    pip install -r ml/requirements.txt
    python ml/train.py            # under a minute on a laptop, without a GPU
    python ml/evaluate.py         # what it detects and how often it is wrong

It has three steps:
  1. A small network learns to predict each variable from the last day of the pond,
     and how far from the prediction it usually lands.
  2. On ponds it has not seen, it measures how large its errors are when nothing is wrong.
  3. It sets the limits so those normal ponds get about one false alarm a month each.
"""

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool
from typing import List, Tuple

import numpy as np

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path[:0] = [os.path.join(_ROOT, "apps", "api"), os.path.dirname(os.path.abspath(__file__))]

import simulate  # noqa: E402
from app.ml import features  # noqa: E402
from app.ml import forecaster as served  # noqa: E402

VERSION = "pond-forecaster-v1"
TRAIN_SEED, CALIBRATION_SEED = 11, 21
START = served.LEARNING_HOURS + 2      # from here on the model may speak
VARIABLES = len(features.VARIABLES)
HORIZONS = len(served.HORIZONS)


# ── Data ──────────────────────────────────────────────────────────────────────

def _cut(args) -> List[Tuple[np.ndarray, ...]]:
    """Inputs, starting values, true values, horizon and position of the chosen readings."""
    ponds, per_pond, seed = args
    rng = np.random.default_rng(seed)
    out = []
    for pond in ponds:
        hours = pond.hours.tolist()
        rows = [features.normalize(v) for v in pond.values.tolist()]
        every = range(features.MIN_READINGS, len(hours))
        chosen = rng.choice(every, min(per_pond, len(every)), replace=False) if per_pond else every
        columns: Tuple[list, ...] = ([], [], [], [], [])
        for i in map(int, chosen):
            now = hours[i]
            first = features.bisect_right(hours, now - features.WINDOW_HOURS)
            for h in [int(rng.integers(HORIZONS))] if per_pond else range(HORIZONS):
                horizon, start = served.HORIZONS[h], first
                if per_pond and rng.random() < 0.25:   # ponds that started reporting a few hours ago
                    start = max(start, features.bisect_right(hours, now - horizon - rng.uniform(6.5, 20)))
                end = features.bisect_right(hours, now - horizon - 1e-6)
                built = features.build(hours[start:end], rows[start:end], end - start, now, now % 24)
                if built:
                    for column, item in zip(columns, (*built, rows[i], h, i)):
                        column.append(item)
        out.append(tuple(np.asarray(c, dtype="float32" if k < 3 else int) for k, c in enumerate(columns)))
    return out


def cut(pool, ponds, per_pond: int = 0, seed: int = 0):
    size = max(1, len(ponds) // 16)
    jobs = [(ponds[i:i + size], per_pond, seed + i) for i in range(0, len(ponds), size)]
    return [item for part in pool.map(_cut, jobs) for item in part]


# ── Network ───────────────────────────────────────────────────────────────────

def fit(inputs: np.ndarray, change: np.ndarray, hidden: int, epochs: int, rate: float = 4e-3):
    """Learns the change and its usual size together, with the likelihood of a Laplace distribution."""
    import torch
    from torch import nn

    torch.manual_seed(0)
    net = nn.Sequential(
        nn.Linear(features.INPUTS, hidden), nn.Tanh(),
        nn.Linear(hidden, hidden), nn.Tanh(),
        nn.Linear(hidden, 2 * VARIABLES),
    )
    x, y = torch.tensor(inputs), torch.tensor(change)
    mean, spread = x.mean(0), x.std(0) + 1e-3
    x = (x - mean) / spread
    batch = 512
    batches = len(x) // batch
    optimizer = torch.optim.AdamW(net.parameters(), rate / 2, weight_decay=1e-3)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, rate, total_steps=epochs * batches)
    for epoch in range(1, epochs + 1):
        order, total = torch.randperm(len(x)), 0.0
        for b in range(batches):
            pick = order[b * batch:(b + 1) * batch]
            out = net(x[pick])
            log_size = out[:, VARIABLES:].clamp(-5, 3)
            loss = (log_size + (y[pick] - out[:, :VARIABLES]).abs() * torch.exp(-log_size)).mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            schedule.step()
            total += loss.item()
        if epoch % 10 == 0:
            print(f"  epoch {epoch}/{epochs}  loss {total / batches:.4f}", flush=True)
    layers = [
        {"weights": m.weight.detach().numpy(), "bias": m.bias.detach().numpy()} for m in net if isinstance(m, nn.Linear)
    ]
    return mean.numpy(), spread.numpy(), layers


def forward(model, inputs: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Same sums as `Forecaster.forward`, for many readings at once."""
    mean, spread, layers = model
    signal = (inputs - mean) / spread
    for i, layer in enumerate(layers):
        signal = signal @ layer["weights"].T + layer["bias"]
        if i < len(layers) - 1:
            signal = np.tanh(signal)
    return signal[:, :VARIABLES], np.exp(signal[:, VARIABLES:].clip(-5, 3))


# ── Limits ────────────────────────────────────────────────────────────────────

def errors_of(model, pond, data) -> Tuple[np.ndarray, np.ndarray]:
    """For each reading, horizon and variable: how strange it is and whether the difference matters."""
    inputs, base, true, horizon, position = data
    change, spread = forward(model, inputs)
    middle = base + change
    size = (true - middle) / np.maximum(spread, served.SMALLEST_SPREAD)
    expected = middle * features.SCALES + np.array(features.CENTERS)
    expected[:, 3] = np.expm1(expected[:, 3])
    counts = np.abs(pond.values[position] - expected) >= served.MINIMUM_DIFFERENCE
    counts &= (size > 0) | np.array(served.WARN_WHEN_LOWER)
    counts &= (np.arange(VARIABLES) < 4) | (pond.values.max(axis=0) > 0)

    strange = np.zeros((len(pond.hours), HORIZONS, VARIABLES), "float32")
    matters = np.zeros_like(strange, dtype=bool)
    strange[position, horizon], matters[position, horizon] = np.abs(size), counts
    return strange, matters


def adjust(pond, strange: np.ndarray, usual: np.ndarray) -> np.ndarray:
    """Divides by how noisy the pond has been lately, like `Forecaster._pond_factor`."""
    out, factor, until = np.zeros_like(strange), None, -np.inf
    for i, now in enumerate(pond.hours):
        if now < START:
            continue
        if now >= until:
            past = [k for k in served.sample_positions(pond.hours, now) if strange[k].any()]
            own = np.sort(strange[past], axis=0)[int(0.8 * (len(past) - 1))]
            factor, until = np.clip(own / usual, 1, served.MAX_FACTOR), now + served.SETTLE_HOURS
        out[i] = strange[i] / factor
    return out


def alarms_per_month(ponds, warnings) -> float:
    """Warnings less than 6 hours apart are the same alarm: the pond keeps one alert open."""
    count = days = 0.0
    for pond, warned in zip(ponds, warnings):
        when = pond.hours[warned]
        count += 0 if not len(when) else 1 + (np.diff(when) > 6).sum()
        days += (pond.hours[-1] - START) / 24
    return 30 * count / days


def calibrate(model, ponds, data, target: float):
    raw = [errors_of(model, pond, d) for pond, d in zip(ponds, data)]
    ready = [pond.hours >= features.MIN_SPAN_HOURS + served.HORIZONS[-1] for pond in ponds]
    usual = np.quantile(np.concatenate([strange[r] for (strange, _), r in zip(raw, ready)]), 0.8, axis=0) + 1e-6
    adjusted = [(adjust(pond, strange, usual), matters) for pond, (strange, matters) in zip(ponds, raw)]
    everything = np.concatenate([strange[pond.hours >= START] for pond, (strange, _) in zip(ponds, adjusted)])

    low, high = 1.0, 6.0        # one reading in 10**x may go over each limit
    for _ in range(12):
        middle = (low + high) / 2
        limits = np.maximum(np.quantile(everything, 1 - 10**-middle, axis=0), 1.5)
        found = alarms_per_month(ponds, [((s / limits > 1) & m).any((1, 2)) for s, m in adjusted])
        low, high = (middle, high) if found > target else (low, middle)
    return usual, np.maximum(np.quantile(everything, 1 - 10**-high, axis=0), 1.5), found


# ── Main ──────────────────────────────────────────────────────────────────────

def _short(array: np.ndarray):
    if array.ndim > 1:
        return [_short(row) for row in array]
    return [float(f"{x:.5g}") for x in array]


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the pond forecaster")
    parser.add_argument("--ponds", type=int, default=1200)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--false-alarms", type=float, default=1.0, help="per pond and month, on normal ponds")
    parser.add_argument("--output", default=served.WEIGHTS_FILE)
    args = parser.parse_args()

    started = time.time()
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        data = cut(pool, simulate.simulate(args.ponds, 8, TRAIN_SEED), per_pond=100, seed=1)
        inputs, base, true = (np.concatenate([d[k] for d in data]) for k in range(3))
        ponds = simulate.simulate(140, 14, CALIBRATION_SEED)
        calibration = cut(pool, ponds)
    print(f"{len(inputs)} examples from {args.ponds} ponds ({time.time() - started:.0f} s)", flush=True)

    model = fit(inputs, true - base, args.hidden, args.epochs)
    usual, limits, found = calibrate(model, ponds, calibration, args.false_alarms)
    print(f"False alarms on the calibration ponds: {found:.2f} per pond and month")

    mean, spread, layers = model
    weights = {
        "version": VERSION,
        "about": {
            "trained_on": "simulated ponds (ml/simulate.py)",
            "examples": len(inputs),
            "ponds": args.ponds,
            "hidden_units": args.hidden,
            "epochs": args.epochs,
            "false_alarm_target_per_month": args.false_alarms,
        },
        "input_mean": _short(mean), "input_spread": _short(spread),
        "layers": [{name: _short(array) for name, array in layer.items()} for layer in layers],
        "usual_error": _short(usual), "limits": _short(limits),
    }
    with open(args.output, "w", encoding="utf-8", newline="\n") as file:
        json.dump(weights, file, separators=(",", ":"))
        file.write("\n")
    print(f"Saved {args.output} ({os.path.getsize(args.output) / 1024:.0f} KB, {time.time() - started:.0f} s)")


if __name__ == "__main__":
    main()
