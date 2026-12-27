"""
Predicts what a pond should read now from its last day and says when it does not.

The limits of a pond tell when a value is bad. This tells when a value is strange for
that pond at that hour, even inside the limits: the oxygen that falls faster than it
does every night, the sensor that starts to drift.

`ml/train.py` trains the network with PyTorch and writes its weights to `forecaster.json`.
Here it only takes sums and products, so the API needs no extra library to run it.
"""

import json
import logging
import os
from dataclasses import dataclass
from math import exp, tanh
from operator import mul
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from app.ml import features
from app.ml.features import VARIABLES, Row

logger = logging.getLogger("app.ml.forecaster")

WEIGHTS_FILE = os.path.join(os.path.dirname(__file__), "forecaster.json")

# Each reading is compared with three predictions: from everything before it, and from
# what was known 2 and 5 hours ago. The last two notice what goes wrong slowly.
HORIZONS = (0.0, 2.0, 5.0)

# Smaller differences than these do not matter to whoever looks after the pond.
MINIMUM_DIFFERENCE = (1.0, 0.3, 1.0, 5.0, 0.08, 0.08)
# Less turbidity, nitrite or ammonia than expected is not a problem.
WARN_WHEN_LOWER = (True, True, True, False, False, False)
SMALLEST_SPREAD = (0.03, 0.04, 0.03, 0.05, 0.1, 0.1)

# Every pond has its own noise. The model learns it from two days of readings and says
# nothing until then.
LEARNING_HOURS = 48.0
SAMPLES = 24
MIN_SAMPLES = 12
SETTLE_HOURS = 6.0
MAX_FACTOR = 5.0
HISTORY_HOURS = LEARNING_HOURS + features.WINDOW_HOURS

# Half a day always includes part of the change between day and night.
STUCK_HOURS = 12.0
STUCK_READINGS = 12
CAN_GET_STUCK = (0, 1, 2)

History = Tuple[Sequence[float], Sequence[Sequence[Optional[float]]]]   # hours and values, oldest first
Grid = List[List[Any]]   # one row per horizon, one column per variable; None is "not known"


@dataclass(frozen=True)
class Surprise:
    variable: str
    value: float
    low: float
    high: float
    strength: float      # 1 is just enough to mention it

    @property
    def is_lower(self) -> bool:
        return self.value < self.low


def usual_error(errors: Sequence[Grid]) -> Grid:
    """The error that 80% of the readings do not reach, for each horizon and variable."""
    def of(h: int, v: int) -> Optional[float]:
        sizes = sorted(grid[h][v] for grid in errors if grid[h][v] is not None)
        return sizes[int(0.8 * (len(sizes) - 1))] if len(sizes) >= MIN_SAMPLES else None

    return [[of(h, v) for v in range(len(VARIABLES))] for h in range(len(HORIZONS))]


def sample_positions(hours: Sequence[float], now: float) -> List[int]:
    """Which past readings tell how noisy this pond is. The last hours are left out: they may be the problem."""
    start = features.bisect_right(hours, now - LEARNING_HOURS)
    end = features.bisect_right(hours, now - SETTLE_HOURS)
    size = end - start
    if size <= SAMPLES:
        return list(range(start, end))
    return [start + i * (size - 1) // (SAMPLES - 1) for i in range(SAMPLES)]


def stuck_variables(hours: Sequence[float], values: Sequence[Sequence[Optional[float]]]) -> List[str]:
    """Sensors that repeat the same number for half a day. Water never stays that still."""
    found = []
    for v in CAN_GET_STUCK:
        latest = values[-1][v]
        if latest is None:
            continue
        since, count = hours[-1], 0
        for hour, row in zip(reversed(hours), reversed(values)):
            if row[v] == latest:
                since, count = hour, count + 1
            elif row[v] is not None:
                break
        if count >= STUCK_READINGS and hours[-1] - since >= STUCK_HOURS:
            found.append(VARIABLES[v])
    return found


def enough_known(hours: Sequence[float], now: float, horizon: float) -> bool:
    """Whether a variable measured at these hours says enough to expect a value of it now."""
    start = features.bisect_right(hours, now - features.WINDOW_HOURS)
    end = features.bisect_right(hours, now - horizon - 1e-6)
    return end - start >= features.MIN_READINGS and now - hours[end - 1] <= features.MAX_GAP_HOURS


class Forecaster:
    def __init__(self, weights: Dict[str, Any]) -> None:
        self.version: str = weights["version"]
        self.about: Dict[str, Any] = weights["about"]
        self._mean, self._spread = weights["input_mean"], weights["input_spread"]
        self._layers = [(layer["weights"], layer["bias"]) for layer in weights["layers"]]
        self._limits: Grid = weights["limits"]
        self._usual: Grid = weights["usual_error"]
        self._factors: Dict[str, Tuple[float, Grid]] = {}

    def forward(self, inputs: Sequence[float]) -> Tuple[List[float], List[float]]:
        """The change each variable should have and how far from it is normal to land."""
        signal = [(x - m) / s for x, m, s in zip(inputs, self._mean, self._spread)]
        last = len(self._layers) - 1
        for i, (weights, bias) in enumerate(self._layers):
            signal = [sum(map(mul, row, signal)) + b for row, b in zip(weights, bias)]
            if i < last:
                signal = [tanh(x) for x in signal]
        size = len(VARIABLES)
        return signal[:size], [exp(min(max(x, -5.0), 3.0)) for x in signal[size:]]

    def _expect(self, hours, rows, now: float, hour_of_day: float, horizon: float):
        """(expected value, usual distance) for each variable, or None without enough history."""
        start = features.bisect_right(hours, now - features.WINDOW_HOURS)
        end = features.bisect_right(hours, now - horizon - 1e-6)
        built = features.build(hours[start:end], rows[start:end], end - start, now, hour_of_day)
        if built is None:
            return None
        inputs, base = built
        change, spread = self.forward(inputs)
        return [b + c for b, c in zip(base, change)], [max(s, m) for s, m in zip(spread, SMALLEST_SPREAD)]

    def _known_factor(self, pond_id: str, now: float) -> Optional[Grid]:
        valid_until, factor = self._factors.get(pond_id, (0.0, None))
        return factor if valid_until - 2 * SETTLE_HOURS < now < valid_until else None

    def _pond_factor(
        self, pond_id: str, hours, past, rows, now: float, to_local: Callable[[float], float]
    ) -> Optional[Grid]:
        """How many times noisier than the training ponds this one is. None while it is still learning."""
        factor = self._known_factor(pond_id, now)
        if factor is not None:
            return factor
        if not hours or now - hours[0] < LEARNING_HOURS:
            return None
        errors = []
        for i in sample_positions(hours, now):
            grid = []
            for horizon in HORIZONS:
                expected = self._expect(hours, rows, hours[i], to_local(hours[i]), horizon)
                if expected is None:
                    break
                grid.append([
                    None if raw is None else abs(x - m) / s for raw, x, m, s in zip(past[i], rows[i], *expected)
                ])
            if len(grid) == len(HORIZONS):
                errors.append(grid)
        if len(errors) < MIN_SAMPLES:
            return None
        factor = [
            [None if own is None else min(max(own / usual, 1.0), MAX_FACTOR) for own, usual in zip(*pair)]
            for pair in zip(usual_error(errors), self._usual)
        ]
        self._factors[pond_id] = (now + SETTLE_HOURS, factor)
        return factor

    def needs_learning(self, pond_id: str, now: float) -> bool:
        """Whether the next check needs the long history, or the last day is enough."""
        return self._known_factor(pond_id, now) is None

    def check(
        self, pond_id: str, history: History, now: float, values: Sequence[Optional[float]],
        to_local: Callable[[float], float],
    ) -> Optional[List[Surprise]]:
        """
        What is strange in a reading, strongest first. An empty list means it is what was
        expected; None, that there is not enough history to say.
        """
        hours, past = history
        rows: List[Row] = [features.normalize(v) for v in features.fill(past)]
        factor = self._pond_factor(pond_id, hours, past, rows, now, to_local)
        if factor is None:
            return None
        reading = features.normalize([0.0 if value is None else value for value in values])
        # Older readings say 0 for the nitrite and ammonia that nobody measured.
        measured = [
            values[v] is not None and (v < 4 or any(row[v] for row in past)) for v in range(len(VARIABLES))
        ]
        known = [
            hours if all(row[v] is not None for row in past)
            else [hour for hour, row in zip(hours, past) if row[v] is not None]
            for v in range(len(VARIABLES))
        ]

        found: Dict[int, Surprise] = {}
        answered = False
        for h, horizon in enumerate(HORIZONS):
            expected = self._expect(hours, rows, now, to_local(now), horizon)
            if expected is None:
                continue
            answered = True
            for v, (middle, spread) in enumerate(zip(*expected)):
                if not measured[v] or factor[h][v] is None or not enough_known(known[v], now, horizon):
                    continue
                reach = self._limits[h][v] * factor[h][v] * spread
                strength = abs(reading[v] - middle) / reach
                lower = reading[v] < middle
                difference = abs(values[v] - features.denormalize(middle, v))
                if (
                    strength <= 1 or difference < MINIMUM_DIFFERENCE[v]
                    or (lower and not WARN_WHEN_LOWER[v])
                ):
                    continue
                if v not in found or strength > found[v].strength:
                    low, high = (features.denormalize(middle + side * reach, v) for side in (-1, 1))
                    found[v] = Surprise(VARIABLES[v], values[v], max(low, 0.0), high, strength)
        if not answered:
            return None
        return sorted(found.values(), key=lambda s: -s.strength)


def load(path: str = WEIGHTS_FILE) -> Optional[Forecaster]:
    try:
        with open(path, encoding="utf-8") as file:
            return Forecaster(json.load(file))
    except (OSError, ValueError, KeyError) as exc:
        logger.warning("Forecaster not available, only the limits will be used: %s", exc)
        return None
