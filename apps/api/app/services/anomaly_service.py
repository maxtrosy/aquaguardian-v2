"""
anomaly_service.py
------------------
Says how good or bad a reading is and why.

Two methods look at it:
  1. Rules: compare it with the limits configured for the pond (always).
  2. Forecast: compare it with what the pond should read at that hour, from its last
     day (if USE_ML_MODEL=true and the pond has two days of readings).

The forecast adds what the limits do not see. It never lowers what they say, and on
its own it never calls a reading critical.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.services import forecast_service
from app.services.forecast_service import Finding

# ── Rules ─────────────────────────────────────────────────────────────────────

RULES_THRESHOLD = 0.4
RULES_ENGINE    = "rules-fallback"
RULES_VERSION   = "rules-v2"
FORECAST_ENGINE = "rules+forecast"

# Hardcoded fallback thresholds — used when no effective settings are provided.
DEFAULT_RULE_THRESHOLDS = {
    "ph_min": 6.5,
    "ph_max": 8.5,
    "temperature_min": 20.0,
    "temperature_max": 32.0,
    "oxygen_min": 4.0,
    "turbidity_max": 50.0,
    "ammonia_max": 0.5,
    "nitrite_max": 0.5,
}


@dataclass(frozen=True)
class Rule:
    code: str
    field: str
    limit: str
    weight: float      # riesgo minimo por salirse del limite
    label: str
    advice: str
    name: str
    unit: str = ""
    span: float = 0.0        # distancia al limite que ya cuenta como riesgo maximo...
    span_limits: float = 0.0  # ...o esa distancia medida en veces el propio limite

    @property
    def is_minimum(self) -> bool:
        return self.limit.endswith("_min")

    def excess(self, value: float, limit: float) -> float:
        return limit - value if self.is_minimum else value - limit

    def risk(self, value: float, limit: float) -> float:
        """0 dentro del rango; desde `weight` justo al salirse hasta 1 muy lejos."""
        excess = self.excess(value, limit)
        if excess <= 0:
            return 0.0
        span = self.span or self.span_limits * limit
        distance = min(excess / span, 1.0) if span > 0 else 1.0
        return self.weight + (1 - self.weight) * distance

    def detail(self, value: float, limit: float) -> str:
        return "{0} en {1:g}{2} ({3} {4:g}{2})".format(
            self.name, round(value, 3), self.unit, "mínimo" if self.is_minimum else "máximo", limit,
        )


RULES = (
    Rule("ph_low", "ph", "ph_min", 0.30, "pH bajo",
         "Verificar acidez del agua y corregir gradualmente.", "pH", span=2.0),
    Rule("ph_high", "ph", "ph_max", 0.30, "pH alto",
         "Revisar alcalinidad y evitar cambios bruscos de agua.", "pH", span=2.0),
    Rule("oxygen_low", "oxygen", "oxygen_min", 0.35, "Oxígeno disuelto bajo",
         "Activar aireadores y reducir alimentación temporalmente.", "Oxígeno disuelto", " mg/L", span_limits=1.0),
    Rule("temperature_high", "temperature", "temperature_max", 0.20, "Temperatura alta",
         "Aumentar monitoreo y revisar exposición solar.", "Temperatura", " °C", span=8.0),
    Rule("temperature_low", "temperature", "temperature_min", 0.10, "Temperatura baja",
         "Verificar condiciones ambientales y actividad de los peces.", "Temperatura", " °C", span=10.0),
    Rule("turbidity_high", "turbidity", "turbidity_max", 0.25, "Turbidez alta",
         "Revisar sólidos suspendidos, filtros y recambio parcial de agua.", "Turbidez", " NTU", span_limits=2.0),
    Rule("ammonia_high", "ammonia", "ammonia_max", 0.25, "Amonio elevado",
         "Suspender alimentación y revisar filtración biológica.", "Amonio", " mg/L", span_limits=2.0),
    Rule("nitrite_high", "nitrite", "nitrite_max", 0.25, "Nitritos elevados",
         "Revisar ciclo biológico y calidad del biofiltro.", "Nitritos", " mg/L", span_limits=2.0),
)

# Una sonda que dejo de medir. Sin aviso, el estanque quedaria sin vigilancia y nadie lo notaria.
FAILED_RISK = 0.3
FAILED = {
    name + "_missing": ("El sensor de {0} no da datos".format(label), "Revisar la sonda y su cable.")
    for name, label in (
        ("temperature", "temperatura"), ("ph", "pH"), ("oxygen", "oxígeno"), ("turbidity", "turbidez"),
    )
}

# Lo que se muestra por cada codigo guardado con la lectura.
EXPLANATIONS = {
    **{rule.code: (rule.label, rule.advice) for rule in RULES}, **forecast_service.TEXTS, **FAILED,
}
NORMAL_TEXT = ("Parámetros dentro del rango esperado", "Continuar monitoreo regular.")
UNKNOWN_TEXT = ("Lectura fuera de los rangos configurados", "Inspeccionar los parámetros del estanque.")

_SEVERITY_RANK = {"normal": 0, "low": 1, "medium": 2, "high": 3, "critical": 3}


def severity_rank(severity: Optional[str]) -> int:
    return _SEVERITY_RANK.get(str(severity or "").lower(), 0)


# Como puede terminar una alerta.
ATTENDED, FALSE_ALARM = "attended", "false_alarm"


def split_flags(flags: Optional[str]) -> Tuple[str, ...]:
    return tuple(code for code in (flags or "").split(",") if code)


def join_flags(flags: Optional[str], more: Sequence[str]) -> str:
    """Los codigos que ya tenia la alerta y los de la lectura nueva, sin repetir."""
    return ",".join(dict.fromkeys([*split_flags(flags), *more]))


def describe_causes(flags: Optional[str]) -> List[Dict[str, str]]:
    """Todo lo que ha pasado mientras la alerta sigue abierta, no solo lo mas grave.

    `source` dice quien lo vio: los limites del estanque, el pronostico o una sonda sin datos.
    """
    causes = []
    for code in split_flags(flags):
        text, advice = EXPLANATIONS.get(code, UNKNOWN_TEXT)
        source = "forecast" if code in forecast_service.TEXTS else "probe" if code in FAILED else "limits"
        causes.append({"text": text, "advice": advice, "source": source})
    return causes


def _threshold(thresholds: Optional[Dict[str, Any]], key: str) -> float:
    """Read an effective threshold, falling back to the hardcoded default."""
    value = (thresholds or {}).get(key)
    return float(DEFAULT_RULE_THRESHOLDS[key] if value is None else value)


def _value(data: Dict[str, Any], field: str) -> Optional[float]:
    value = data.get(field)
    return data.get("dissolved_oxygen") if value is None and field == "oxygen" else value


def _violations(data: Dict[str, Any], thresholds: Optional[Dict[str, Any]] = None) -> List[Tuple[Rule, float, str]]:
    """(regla, riesgo, detalle) de lo que esta fuera de rango, lo mas grave primero."""
    found = []
    for rule in RULES:
        value, limit = _value(data, rule.field), _threshold(thresholds, rule.limit)
        if value is None:
            continue
        risk = rule.risk(value, limit)
        if risk > 0:
            found.append((rule, risk, rule.detail(value, limit)))
    return sorted(found, key=lambda item: -item[1])


def _explain(flags: List[str]) -> Tuple[List[str], List[str]]:
    texts = [EXPLANATIONS.get(code, UNKNOWN_TEXT) for code in flags] or [NORMAL_TEXT]
    return [text for text, _ in texts], list(dict.fromkeys(advice for _, advice in texts))


def explain_stored(flags: Optional[str], is_anomaly: bool, values: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Motivos y consejos de una lectura guardada.

    Las lecturas viejas no guardaron el motivo: se reconstruye con los limites
    por defecto y, si ninguno lo explica, se dice sin inventar una causa.
    """
    if flags is None and is_anomaly:
        codes = [rule.code for rule, _, _ in _violations(values)]
        return _explain(codes) if codes else ([UNKNOWN_TEXT[0]], [UNKNOWN_TEXT[1]])
    return _explain(list(split_flags(flags)))


def alert_text(analysis: Dict[str, Any]) -> Tuple[str, str]:
    """Titulo y mensaje de la alerta: que paso y con que valores."""
    labels = analysis["messages"]
    if len(labels) > 2:
        only_limits = not any(code in forecast_service.TEXTS or code in FAILED for code in analysis.get("flags", []))
        title = "{0} parámetros fuera de {1}".format(len(labels), "rango" if only_limits else "lo normal")
    else:
        title = " y ".join([labels[0], *(label[0].lower() + label[1:] for label in labels[1:])])
    return title, ". ".join(analysis.get("details") or labels) + "."


# ── Analysis ──────────────────────────────────────────────────────────────────

def _level(score: float, is_anomaly: bool) -> Tuple[str, str]:
    """(severity, status) for a score."""
    if not is_anomaly:
        return "normal", "normal"
    if score < 0.40:
        return "low", "warning"
    if score < 0.75:
        return "medium", "warning"
    return "high", "critical"


def analyze_measurement(
    data: Dict[str, Any],
    thresholds: Optional[Dict[str, Any]] = None,
    forecast: Optional[List[Finding]] = None,
    failed: Sequence[str] = (),
) -> Dict[str, Any]:
    """
    Analyze a measurement dict and return the anomaly result.

    ``thresholds`` are the limits configured for the pond; without them the defaults
    apply. ``forecast`` is what `forecast_service.check` found, or None if it had
    nothing to compare with. ``failed`` are the parameters whose probe stopped working.
    A parameter without a value is never compared. Always returns a dict with keys:
      score, anomaly_score, threshold, is_anomaly, severity, status, flags,
      messages, details, recommendations, model_version, engine
    """
    violations = _violations(data, thresholds)
    broken = {rule.field for rule, _, _ in violations}
    # Of a value that already broke its limit, the limit is all there is to say.
    unusual = [finding for finding in forecast or [] if finding.variable not in broken]
    unusual += [Finding(name + "_missing", name, FAILED_RISK, FAILED[name + "_missing"][0]) for name in failed]

    score = min(sum(risk for _, risk, _ in violations), 1.0)
    score = round(max([score, *(finding.risk for finding in unusual)]), 4)
    flags = [rule.code for rule, _, _ in violations] + [finding.code for finding in unusual]
    severity, status = _level(score, bool(flags))
    messages, recommendations = _explain(flags)
    forecaster = forecast_service.get_forecaster() if forecast is not None else None
    return {
        "score": score,
        "anomaly_score": score,
        "threshold": RULES_THRESHOLD,
        "is_anomaly": bool(flags),
        "severity": severity,
        "status": status,
        "flags": flags,
        "messages": messages,
        "details": [detail for _, _, detail in violations] + [finding.detail for finding in unusual],
        "recommendations": recommendations,
        "model_version": forecaster.version if forecaster else RULES_VERSION,
        "engine": FORECAST_ENGINE if forecaster else RULES_ENGINE,
    }


def get_engine_status() -> Dict[str, Any]:
    """Return current engine status info for /ml/status endpoint."""
    forecaster = forecast_service.get_forecaster()
    if forecaster:
        return {
            "engine": FORECAST_ENGINE,
            "model_available": True,
            "model_version": forecaster.version,
            "framework": "rules + neural network",
            "message": "Limits of each pond plus a forecast of what it should read.",
        }
    return {
        "engine": RULES_ENGINE,
        "model_available": False,
        "model_version": RULES_VERSION,
        "framework": "rules",
        "message": "Limits of each pond. Set USE_ML_MODEL=true to add the forecast.",
    }


def get_engine_metadata() -> Dict[str, Any]:
    """Return what the active engine reads, returns and was trained with."""
    forecaster = forecast_service.get_forecaster()
    status = get_engine_status()
    return {
        "model_name": "AquaGuardian Anomaly Engine",
        "model_version": status["model_version"],
        "framework": status["framework"],
        "threshold": RULES_THRESHOLD,
        "features": ["temperature", "ph", "oxygen", "turbidity", "nitrite", "ammonia"],
        "input_features": [
            "temperature", "ph", "oxygen", "dissolved_oxygen",
            "turbidity", "nitrite", "ammonia",
        ],
        "output": [
            "score", "anomaly_score", "threshold", "is_anomaly",
            "severity", "status", "flags", "messages", "details", "recommendations",
            "model_version", "engine",
        ],
        "forecast": forecast_service.describe(forecaster) if forecaster else None,
    }
