from typing import Any, Dict, List

from app.core.config import settings


THRESHOLD = 0.4


def _oxygen_value(data: Dict[str, Any]) -> float:
    oxygen = data.get("oxygen")
    if oxygen is not None:
        return float(oxygen)
    dissolved_oxygen = data.get("dissolved_oxygen")
    if dissolved_oxygen is not None:
        return float(dissolved_oxygen)
    return 0.0


def analyze_measurement(data: Dict[str, Any]) -> Dict[str, Any]:
    messages: List[str] = []
    recommendations: List[str] = []
    score = 0.0
    oxygen = _oxygen_value(data)

    if data["ph"] < 6.5:
        messages.append("pH bajo")
        recommendations.append("Verificar acidez del agua y corregir gradualmente.")
        score += 0.30
    if data["ph"] > 8.5:
        messages.append("pH alto")
        recommendations.append("Revisar alcalinidad y evitar cambios bruscos de agua.")
        score += 0.30
    if oxygen < 4.0:
        messages.append("Oxigeno disuelto bajo")
        recommendations.append("Activar aireadores y reducir alimentacion temporalmente.")
        score += 0.35
    if data["temperature"] > 32.0:
        messages.append("Temperatura alta")
        recommendations.append("Aumentar monitoreo y revisar exposicion solar.")
        score += 0.20
    if data["temperature"] < 20.0:
        messages.append("Temperatura baja")
        recommendations.append("Verificar condiciones ambientales y actividad de los peces.")
        score += 0.10
    if data["turbidity"] > 50.0:
        messages.append("Turbidez alta")
        recommendations.append("Revisar solidos suspendidos, filtros y recambio parcial de agua.")
        score += 0.25
    if data.get("ammonia", 0.0) > 0.5:
        messages.append("Amonio elevado")
        recommendations.append("Suspender alimentacion y revisar filtracion biologica.")
        score += 0.25
    if data.get("nitrite", 0.0) > 0.5:
        messages.append("Nitritos elevados")
        recommendations.append("Revisar ciclo biologico y calidad del biofiltro.")
        score += 0.25

    score = round(min(score, 1.0), 4)

    if score == 0:
        severity = "normal"
        status = "normal"
        is_anomaly = False
        messages.append("Parametros dentro del rango esperado")
        recommendations.append("Continuar monitoreo regular.")
    elif score < 0.40:
        severity = "low"
        status = "warning"
        is_anomaly = True
    elif score < 0.75:
        severity = "medium"
        status = "warning"
        is_anomaly = True
    else:
        severity = "high"
        status = "critical"
        is_anomaly = True

    return {
        "score": score,
        "anomaly_score": score,
        "threshold": THRESHOLD,
        "is_anomaly": is_anomaly,
        "severity": severity,
        "status": status,
        "messages": messages,
        "recommendations": recommendations,
        "model_version": settings.model_version,
    }
