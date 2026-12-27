"""
evaluate.py
-----------
Measures the forecaster next to the limits, reading by reading, with the same code the API runs.

    python ml/evaluate.py            # a minute and a half
    python ml/evaluate.py --unseen   # on ponds that work differently from the training ones

It answers three questions:
  - How many faults does each one notice, and how long does it take?
  - How many times a month does it warn when nothing is wrong?
  - How much of that holds on ponds the simulator did not teach?

Everything is simulated. These numbers compare the two methods; they do not say how well
either will do in a real pond.
"""

import argparse
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path[:0] = [os.path.join(_ROOT, "apps", "api"), os.path.dirname(os.path.abspath(__file__))]

import simulate  # noqa: E402
from app.ml import forecaster as served  # noqa: E402
from app.services.anomaly_service import DEFAULT_RULE_THRESHOLDS, RULES  # noqa: E402

NORMAL_SEED, FAULT_SEED, UNSEEN_SEED = 31, 300, 7000
START = served.LEARNING_HOURS + 2


def breaks_limits(values: np.ndarray) -> bool:
    reading = dict(zip(simulate.VARIABLES, values))
    return any(rule.excess(reading[rule.field], DEFAULT_RULE_THRESHOLDS[rule.limit]) > 0 for rule in RULES)


def replay(job):
    """Sends the readings one by one. Returns their hours and what each method said."""
    pond, weights = job
    model = served.load(weights)
    hours, values = pond.hours.tolist(), pond.values.tolist()
    first = max(START, pond.fault_start) if pond.fault else START
    last = pond.fault_start + simulate.FAULTS[pond.fault] if pond.fault else np.inf
    out = []
    for i, now in enumerate(hours):
        if not first <= now <= last:
            continue
        old = served.features.bisect_right(hours, now - served.HISTORY_HOURS)
        history = (hours[old:i], values[old:i])
        surprises = model.check("pond", history, now, values[i], lambda hour: hour % 24)
        stuck = served.stuck_variables((*history[0], now), (*history[1], values[i]))
        out.append((now, breaks_limits(pond.values[i]), bool(surprises) or bool(stuck)))
    return np.array(out).reshape(-1, 3)


def false_alarms(ponds, results, *columns: int) -> float:
    """Per pond and month. Warnings less than 6 hours apart are the same alarm."""
    count = days = 0.0
    for pond, seen in zip(ponds, results):
        when = seen[seen[:, list(columns)].any(axis=1), 0]
        count += 0 if not len(when) else 1 + (np.diff(when) > 6).sum()
        days += (pond.hours[-1] - START) / 24
    return 30 * count / days


def first_hour(pond, seen, *columns: int) -> float:
    when = seen[seen[:, list(columns)].any(axis=1), 0]
    return when[0] - pond.fault_start if len(when) else np.inf


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the forecaster with the limits")
    parser.add_argument("--unseen", action="store_true", help="use ponds of a different kind")
    parser.add_argument("--normal", type=int, default=32, help="normal ponds, two weeks each")
    parser.add_argument("--faulty", type=int, default=50, help="ponds for each fault")
    parser.add_argument("--weights", default=served.WEIGHTS_FILE, help="file written by train.py")
    args = parser.parse_args()

    started, offset = time.time(), UNSEEN_SEED if args.unseen else 0
    normal = simulate.simulate(args.normal, 14, NORMAL_SEED + offset, unseen=args.unseen)
    groups = {
        fault: simulate.simulate(args.faulty, 7, FAULT_SEED + offset + i, fault=fault, unseen=args.unseen)
        for i, fault in enumerate(simulate.FAULTS)
    }
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        calm = pool.map(replay, [(p, args.weights) for p in normal], chunksize=1)
        found = {fault: pool.map(replay, [(p, args.weights) for p in ponds], chunksize=4) for fault, ponds in groups.items()}

    print(f"\nFalse alarms per pond and month: limits {false_alarms(normal, calm, 1):.1f}, "
          f"forecast {false_alarms(normal, calm, 2):.1f}, both {false_alarms(normal, calm, 1, 2):.1f}\n")
    print(f"{'Fault':18}{'limits':>8}{'forecast':>10}{'both':>7}   hours to notice, limits / both")
    totals = []
    for fault, results in found.items():
        times = np.array([
            [first_hour(p, seen, 1), first_hour(p, seen, 2), first_hour(p, seen, 1, 2)]
            for p, seen in zip(groups[fault], results)
        ])
        share = 100 * np.isfinite(times).mean(axis=0)
        totals.append(share)
        by_limits = np.isfinite(times[:, 0])
        wait = "-" if not by_limits.any() else "{:.1f} / {:.1f}".format(
            *np.median(times[by_limits][:, [0, 2]], axis=0)
        )
        print(f"{fault:18}{share[0]:7.0f}%{share[1]:9.0f}%{share[2]:6.0f}%   {wait}  ({by_limits.sum()} ponds)")
    print("{:18}{:7.0f}%{:9.0f}%{:6.0f}%".format("average", *np.mean(totals, axis=0)))
    print(f"\n{time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
