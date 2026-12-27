"""
What the forecaster looks at: how the pond has behaved in the last day.

Plain Python on purpose. Training and the API run this same code, so the model
never sees in production something different from what it learned with.
"""

from bisect import bisect_right
from math import cos, expm1, log1p, pi, sin
from typing import List, Optional, Sequence, Tuple

VARIABLES = ("temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia")

# Typical value and size of a change. Turbidity is compared in logarithm.
CENTERS = (27.0, 7.4, 7.0, 3.0, 0.1, 0.1)
SCALES = (1.5, 0.3, 2.0, 0.4, 0.05, 0.05)

LAGS = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 12.0, 16.0, 20.0)   # hours before the last known reading
WINDOW_HOURS = 30.0   # a day before the last known reading, even when looking 5 hours ahead
MIN_READINGS = 8
MIN_SPAN_HOURS = 6.0
MAX_GAP_HOURS = 8.0

Row = Tuple[float, ...]


def normalize(values: Sequence[float]) -> Row:
    return tuple(
        ((log1p(max(v, 0.0)) if i == 3 else v) - CENTERS[i]) / SCALES[i] for i, v in enumerate(values)
    )


def fill(readings: Sequence[Sequence[Optional[float]]]) -> List[List[float]]:
    """
    Gives each missing value the last one known, so a broken probe does not hide the
    others. The caller must not judge a variable by values that were filled in.
    """
    filled = []
    for i, column in enumerate(zip(*readings)):
        # Never measured: the usual value, or nothing at all for nitrite and ammonia.
        unknown = denormalize(0.0, i) if i < 4 else 0.0
        last = next((value for value in column if value is not None), unknown)
        values = []
        for value in column:
            last = last if value is None else value
            values.append(last)
        filled.append(values)
    return [list(row) for row in zip(*filled)]


def denormalize(value: float, index: int) -> float:
    raw = value * SCALES[index] + CENTERS[index]
    return expm1(raw) if index == 3 else raw


def _at(hours: Sequence[float], rows: Sequence[Row], count: int, hour: float) -> Row:
    """The reading at `hour`, joining the two around it with a straight line."""
    right = bisect_right(hours, hour, 0, count)
    if right == 0:
        return rows[0]
    if right == count:
        return rows[count - 1]
    before, after = hours[right - 1], hours[right]
    share = (hour - before) / (after - before) if after > before else 0.0
    return tuple(a + (b - a) * share for a, b in zip(rows[right - 1], rows[right]))


def build(
    hours: Sequence[float], rows: Sequence[Row], count: int, target: float, hour_of_day: float
) -> Optional[Tuple[List[float], Row]]:
    """
    Inputs to predict the reading at `target` from the first `count` readings, and the
    value that prediction starts from. None if they say too little about the pond.
    """
    if count < MIN_READINGS:
        return None
    last = hours[count - 1]
    span, gap = last - hours[0], target - last
    if span < MIN_SPAN_HOURS or gap > MAX_GAP_HOURS:
        return None

    base = _at(hours, rows, count, last)
    inputs: List[float] = list(base)
    for lag in LAGS[1:]:
        inputs += [b - v for b, v in zip(base, _at(hours, rows, count, last - lag))]
    # What the water did yesterday between these same two hours.
    then, now = _at(hours, rows, count, last - 24), _at(hours, rows, count, min(target - 24, last))
    known = 1.0 if span >= 23 else 0.0
    inputs += [(b - a) * known for a, b in zip(then, now)]
    inputs += [(b - a) * known for a, b in zip(then, base)]

    angle = 2 * pi * hour_of_day / 24
    inputs += [sin(angle), cos(angle), sin(2 * angle), cos(2 * angle), log1p(gap), min(span, 24.0) / 24, known]
    return inputs, base


INPUTS = len(VARIABLES) * (len(LAGS) + 2) + 7
