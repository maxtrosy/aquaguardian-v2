"""
simulate.py
-----------
Simulated fish ponds to train and test the forecaster. There is no real data yet.

Each pond follows a mass balance in 10-minute steps, so its variables move together
like they do in the water:
  - Oxygen rises with photosynthesis by day, falls with respiration at night and
    tends to saturation, which depends on temperature (Benson & Krause, 1984).
  - pH follows oxygen, because algae take CO2 out of the water when they produce it.
  - Ammonia enters with the feed and bacteria turn it into nitrite.
  - Rain clouds the water, cools it and dims the light.

The parameters are drawn for each pond from ranges chosen by hand. They are plausible
for warm-water ponds, not measured in a real one.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

VARIABLES = ("temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia")
STEP_HOURS = 1 / 6

# What can go wrong, and for how long it is looked at.
FAULTS: Dict[str, float] = {
    "aeration_failure": 12.0,
    "algae_collapse": 24.0,
    "ammonia_buildup": 36.0,
    "ph_discharge": 12.0,
    "sediment_inflow": 12.0,
    "thermal_shock": 12.0,
    "stuck_sensor": 24.0,
    "sensor_drift": 36.0,
    "wrong_reading": 0.2,
}


@dataclass
class Pond:
    hours: np.ndarray                 # hours since midnight of the first day
    values: np.ndarray                # one row per reading, one column per variable
    fault: Optional[str] = None
    fault_start: float = np.inf
    fault_variables: List[str] = field(default_factory=list)


def oxygen_saturation(celsius: np.ndarray) -> np.ndarray:
    """mg/L in fresh water at sea level (Benson & Krause, 1984)."""
    k = celsius + 273.15
    return np.exp(-139.34411 + 1.575701e5 / k - 6.642308e7 / k**2 + 1.243800e10 / k**3 - 8.621949e11 / k**4)


def _smooth_noise(rng, steps: int, ponds: int, hours: float) -> np.ndarray:
    """Noise with unit deviation that takes about `hours` to change."""
    keep = np.exp(-STEP_HOURS / hours)
    out = np.empty((steps, ponds))
    out[0] = rng.standard_normal(ponds)
    shocks = rng.standard_normal((steps, ponds)) * np.sqrt(1 - keep**2)
    for i in range(1, steps):
        out[i] = keep * out[i - 1] + shocks[i]
    return out


def simulate(ponds: int, days: int, seed: int, fault: Optional[str] = None, unseen: bool = False) -> List[Pond]:
    """
    `unseen` draws ponds that differ from the training ones in kind, not only in size: algae
    that stop responding to strong light, cold fronts, afternoon wind that stirs the bottom,
    sensors with bursts of error, and a station that reports more often at night. It shows
    how much of the result depends on the simulator.
    """
    rng = np.random.default_rng(seed)
    steps = int(days * 24 / STEP_HOURS)
    clock = np.arange(steps) * STEP_HOURS
    hour = clock % 24
    pick = lambda low, high: rng.uniform(low, high, ponds)  # noqa: E731
    some = lambda share: rng.random(ponds) < share  # noqa: E731
    wide = pick(1.2, 2.0) if unseen else pick(0.6, 1.8)
    noise = pick(1.2, 2.4) if unseen else np.exp(pick(np.log(0.5), np.log(2.4)))

    # When each fault starts: after three days of normal readings.
    start = rng.uniform(72, days * 24 - 38, ponds) if fault else np.full(ponds, np.inf)
    since = clock[:, None] - start[None, :]
    active = since >= 0
    ramp = lambda hours: np.clip(since / hours, 0, 1)  # noqa: E731

    # Weather: cloudy days, rain and passing clouds.
    solar_shift = pick(-0.7, 0.7)
    sun = np.sin(np.pi * (hour[:, None] - solar_shift - 6) / 12).clip(0)
    clouds = np.repeat(rng.beta(5, 2, (days + 1, ponds)), int(24 / STEP_HOURS), axis=0)[:steps]
    rain = np.zeros((steps, ponds))
    rain_start = rng.random((steps, ponds)) < STEP_HOURS / 24 / (7 / wide)
    rain_size = rng.uniform(0.3, 1.0, (steps, ponds))
    fade = np.exp(-STEP_HOURS / 14)
    for i in range(1, steps):
        rain[i] = rain[i - 1] * fade + np.where(rain_start[i], rain_size[i], 0)
    light = sun * clouds * np.exp(-0.5 * rain) * (1 + 0.12 * _smooth_noise(rng, steps, ponds, 1.0)).clip(0.2)

    temperature = (
        pick(25.5, 29.0)
        + pick(0.5, 1.7) * wide * clouds * np.sin(2 * np.pi * (hour[:, None] - solar_shift - 9.5) / 24)
        + 0.5 * _smooth_noise(rng, steps, ponds, 40)
        - 0.7 * rain
    )
    if unseen:
        light = 1.25 * np.tanh(1.6 * light)
        front = pick(80, 260)
        temperature -= pick(1.0, 2.5) * np.exp(-(((clock[:, None] - front) / 20) ** 2))
    if fault == "thermal_shock":
        temperature += np.where(rng.random(ponds) < 0.5, -1, 1) * pick(2.5, 4.5) * ramp(pick(1, 4))

    # Oxygen, ammonia and nitrite.
    production, respiration = pick(0.8, 2.2) * wide, pick(0.18, 0.42)
    aeration, feed = pick(0.10, 0.30), pick(0.004, 0.016)
    nitrify, nitrify_2 = pick(0.05, 0.11), pick(0.07, 0.16)
    # Some ponds run the aerators on a timer and some change part of the water every few days.
    on, off = pick(18, 24), pick(3, 8)
    timer = np.where((hour[:, None] >= on) | (hour[:, None] < off), pick(1.3, 3.0), 0.8)
    aeration = aeration * np.where(some(0.4), timer, 1.0)
    renewed = ((clock[:, None] - pick(6, 17)) % pick(48, 170) < 2) & some(0.4)
    saturation = oxygen_saturation(temperature)
    warm = 1.047 ** (temperature - 27)
    feeding = np.isin(np.floor(hour), (8, 12, 16)).astype(float)[:, None] * 8  # three meals, 1 on average
    gain, loss, exchange, waste, bacteria = (np.ones((steps, ponds)) for _ in range(5))
    if fault == "aeration_failure":
        exchange = np.where(active, pick(0.05, 0.25), 1)
        loss = np.where(active, pick(1.3, 2.0), 1)
    elif fault == "algae_collapse":
        gain, loss = 1 - pick(0.75, 0.95) * ramp(6), 1 + pick(0.4, 1.0) * ramp(6)
        waste = 1 + 3 * ramp(6)
    elif fault == "ammonia_buildup":
        waste, bacteria = 1 + pick(3, 8) * ramp(2), 1 - pick(0.6, 0.9) * ramp(4)

    oxygen, ammonia, nitrite = (np.empty((steps, ponds)) for _ in range(3))
    o, a, n = saturation[0] * 0.8, feed / nitrify, feed / nitrify_2
    for i in range(steps):
        o = o + STEP_HOURS * (
            production * light[i] * gain[i] - respiration * warm[i] * loss[i]
            + aeration[i] * exchange[i] * (saturation[i] - o)
        )
        turned = nitrify * bacteria[i] * warm[i] * a
        a = a + STEP_HOURS * (feed * feeding[i] * waste[i] - turned)
        n = n + STEP_HOURS * (turned - nitrify_2 * bacteria[i] * n)
        kept = np.where(renewed[i], 0.97, 1.0)
        o, a, n = o.clip(0.05), a.clip(0) * kept, n.clip(0) * kept
        oxygen[i], ammonia[i], nitrite[i] = o, a, n
    oxygen += 0.12 * _smooth_noise(rng, steps, ponds, 2)

    ph = pick(7.0, 7.6) + pick(0.04, 0.10) * (oxygen - 6.5) + 0.05 * _smooth_noise(rng, steps, ponds, 20)
    if fault == "ph_discharge":
        ph += np.where(rng.random(ponds) < 0.6, -1, 1) * pick(0.5, 1.0) * ramp(pick(0.5, 3))

    turbidity = pick(8, 26) * np.exp(0.12 * _smooth_noise(rng, steps, ponds, 8)) + 14 * rain
    if unseen:
        turbidity *= 1 + pick(0.1, 0.4) * np.exp(-(((hour[:, None] - 15) / 2) ** 2))
    if fault == "sediment_inflow":
        turbidity += pick(20, 60) * ramp(pick(0.3, 2))

    truth = np.stack([temperature, ph, oxygen, turbidity, nitrite, ammonia], axis=2)
    out = []
    for p in range(ponds):
        out.append(_read(rng, clock, truth[:, p], noise[p], fault, start[p], unseen))
    return out


def _read(rng, clock, truth, noise, fault, start, unseen) -> Pond:
    """What the sensors of one pond report: every 10 to 60 minutes, with noise and gaps."""
    if unseen:  # every 10 minutes at night, every 20 by day
        kept = np.flatnonzero((clock % 24 < 6) | (clock % 24 >= 18) | (np.arange(len(clock)) % 2 == 0))
    else:
        every = rng.choice([1, 1, 2, 3, 6])
        kept = np.arange(rng.integers(every), len(clock), every)
    kept = kept[rng.random(len(kept)) > 0.03]
    hours, values = clock[kept] + rng.uniform(0, 0.03, len(kept)), truth[kept].copy()

    size = rng.uniform(0.7, 1.3, 6) * noise
    values[:, 0] += rng.normal(0, 0.08 * size[0], len(kept))
    values[:, 1] += rng.normal(0, 0.03 * size[1], len(kept))
    values[:, 2] += rng.normal(0, 0.10 * size[2], len(kept))
    values[:, 3] *= 1 + rng.normal(0, 0.05 * size[3], len(kept))
    values[:, 4:] += rng.normal(0, 0.008, (len(kept), 2)) * size[4:]
    off = rng.random((len(kept), 4)) < rng.uniform(0, 1 / 300)  # now and then a reading is slightly off
    values[:, :4] += off * rng.normal(0, 1, (len(kept), 4)) * (0.4, 0.12, 0.5, 2.0)
    if unseen:
        burst = rng.standard_t(3, (len(kept), 4)) * (np.sin(hours * 2 * np.pi / rng.uniform(30, 70)) > 0.9)[:, None]
        values[:, :4] += burst * (0.10, 0.04, 0.12, 0.8)
    if fault != "ammonia_buildup" and rng.random() < 0.4:
        values[:, 4:] = 0.0  # many stations do not measure nitrite and ammonia

    touched: List[str] = []
    after = np.flatnonzero(hours >= start)
    if fault in ("stuck_sensor", "sensor_drift", "wrong_reading") and len(after):
        column = int(rng.choice([1, 2] if fault == "sensor_drift" else [0, 1, 2]))
        touched, swing = [VARIABLES[column]], (3.0, 0.7, 2.5)[column] * rng.uniform(0.8, 1.6) * rng.choice([-1, 1])
        if fault == "stuck_sensor":
            values[after, column] = values[after[0], column]
        elif fault == "sensor_drift":
            values[after, column] += swing * np.clip((hours[after] - start) / 24, 0, 1.5)
        else:
            values[after[0], column] += swing

    values[:, 1] = values[:, 1].clip(0, 14)
    values[:, 2:] = values[:, 2:].clip(0)
    start = float(hours[after[0]]) if len(after) else np.inf
    return Pond(hours, np.round(values, 2), fault, start, touched)
