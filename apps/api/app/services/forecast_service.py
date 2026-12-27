"""Lo que el pronostico del estanque tiene que decir de cada lectura.

Los limites avisan cuando un valor es malo. Esto avisa cuando un valor es raro para
ese estanque a esa hora, aunque siga dentro de los limites, y cuando un sensor se
queda pegado. Solo se usa con USE_ML_MODEL=true (ver app/ml/forecaster.py).
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.core.config import settings
from app.ml import forecaster as model
from app.ml.features import VARIABLES, WINDOW_HOURS

logger = logging.getLogger("app.services.forecast_service")

# El agua se calienta y las algas producen oxigeno segun la hora del estanque, no la UTC.
LOCAL_UTC_OFFSET = -5
_EPOCH = datetime(1970, 1, 1)

NEW_WATER = "Revisar si entró agua nueva o algún producto al estanque y repetir la medición."
WEATHER = "Comprobar el sensor y revisar si entró agua nueva o cambió el clima."
FEED = "Reducir la alimentación y volver a medir en unas horas."

# codigo -> (motivo, consejo)
TEXTS = {
    "oxygen_unusual_low": ("Oxígeno disuelto más bajo de lo esperado",
                           "Revisar que los aireadores funcionen y repetir la medición."),
    "oxygen_unusual_high": ("Oxígeno disuelto más alto de lo esperado",
                            "Comprobar el sensor; también puede haber demasiadas algas."),
    "ph_unusual_low": ("pH más bajo de lo esperado", NEW_WATER),
    "ph_unusual_high": ("pH más alto de lo esperado", NEW_WATER),
    "temperature_unusual_low": ("Temperatura más baja de lo esperado", WEATHER),
    "temperature_unusual_high": ("Temperatura más alta de lo esperado", WEATHER),
    "turbidity_unusual_high": ("Turbidez más alta de lo esperado",
                               "Revisar si entró tierra o agua de lluvia, o si se removió el fondo."),
    "ammonia_unusual_high": ("Amonio más alto de lo esperado", FEED),
    "nitrite_unusual_high": ("Nitritos más altos de lo esperado", FEED),
    "oxygen_stuck": ("El sensor de oxígeno repite el mismo valor",
                     "Revisar el sensor: puede estar dañado o fuera del agua."),
    "ph_stuck": ("El sensor de pH repite el mismo valor",
                 "Revisar el sensor: puede estar dañado o fuera del agua."),
    "temperature_stuck": ("El sensor de temperatura repite el mismo valor",
                          "Revisar el sensor: puede estar dañado o fuera del agua."),
}
NAMES = {
    "temperature": ("Temperatura", " °C"), "ph": ("pH", ""), "oxygen": ("Oxígeno disuelto", " mg/L"),
    "turbidity": ("Turbidez", " NTU"), "nitrite": ("Nitritos", " mg/L"), "ammonia": ("Amonio", " mg/L"),
}

# Un valor raro nunca es critico por si solo: eso lo deciden los limites del estanque.
STUCK_RISK = 0.3
MAX_RISK = 0.7

# Cada falsa alarma hace que esa misma causa tenga que ser un 25 % mas rara para avisar.
FALSE_ALARM_STEP = 1.25
MAX_TOLERANCE = 2.0


@dataclass(frozen=True)
class Finding:
    code: str
    variable: str
    risk: float
    detail: str


@lru_cache(maxsize=1)
def _load() -> Optional[model.Forecaster]:
    return model.load()


def get_forecaster() -> Optional[model.Forecaster]:
    return _load() if settings.use_ml_model else None


def _hours(moment: datetime) -> float:
    return (moment - _EPOCH).total_seconds() / 3600


def _hour_of_day(hours: float) -> float:
    return (hours + LOCAL_UTC_OFFSET) % 24


def history_start(pond_id: str, now: datetime) -> Optional[datetime]:
    """Desde cuando hacen falta las lecturas del estanque. None si no se van a usar."""
    forecaster = get_forecaster()
    if forecaster is None:
        return None
    learning = forecaster.needs_learning(pond_id, _hours(now))
    return now - timedelta(hours=model.HISTORY_HOURS if learning else WINDOW_HOURS)


def _number(value: float) -> str:
    return "{0:.2f}".format(value) if value < 1 else "{0:.1f}".format(value)


def _unusual(surprise: model.Surprise, tolerance: Dict[str, float]) -> Optional[Finding]:
    code = "{0}_unusual_{1}".format(surprise.variable, "low" if surprise.is_lower else "high")
    strength = surprise.strength / tolerance.get(code, 1.0)
    if strength <= 1:
        return None
    name, unit = NAMES[surprise.variable]
    return Finding(
        code=code,
        variable=surprise.variable,
        risk=round(min(0.2 * strength, MAX_RISK), 4),
        detail="{0} en {1:g}{2} (a esta hora se esperaba entre {3} y {4})".format(
            name, round(surprise.value, 3), unit, _number(surprise.low), _number(surprise.high)
        ),
    )


def _stuck(variable: str, value: float) -> Finding:
    name, unit = NAMES[variable]
    return Finding(
        code=variable + "_stuck", variable=variable, risk=STUCK_RISK,
        detail="{0} lleva {1:g} horas o más en {2:g}{3}".format(name, model.STUCK_HOURS, round(value, 3), unit),
    )


def check(
    pond_id: str,
    data: Dict[str, Any],
    now: datetime,
    readings: Sequence[Tuple[datetime, Sequence[Optional[float]]]],
    tolerance: Optional[Dict[str, float]] = None,
) -> Optional[List[Finding]]:
    """
    Lo raro de una lectura frente a las anteriores del estanque (de la mas vieja a la
    mas nueva). None si no hay historia suficiente para decir algo. `tolerance` dice,
    por codigo, cuantas veces mas raro que lo normal tiene que ser un valor.
    """
    forecaster = get_forecaster()
    if forecaster is None or not readings:
        return None
    try:
        hours = [_hours(moment) for moment, _ in readings]
        past = [values for _, values in readings]
        reading = [data[name] for name in VARIABLES]
        surprises = forecaster.check(pond_id, (hours, past), _hours(now), reading, _hour_of_day)
        stuck = model.stuck_variables([*hours, _hours(now)], [*past, reading])
    except Exception:  # noqa: BLE001 - una lectura no se pierde porque falle el pronostico
        logger.exception("The forecaster failed; only the limits were used")
        return None
    if surprises is None and not stuck:
        return None
    value_of = dict(zip(VARIABLES, reading))
    findings = [_stuck(name, value_of[name]) for name in stuck]
    unusual = [_unusual(s, tolerance or {}) for s in surprises or [] if s.variable not in stuck]
    findings += [finding for finding in unusual if finding]
    return sorted(findings, key=lambda finding: -finding.risk)


def describe(forecaster: model.Forecaster) -> Dict[str, Any]:
    return {
        **forecaster.about,
        "history_hours_needed": model.LEARNING_HOURS,
        "compares_with_hours_ago": list(model.HORIZONS),
    }
