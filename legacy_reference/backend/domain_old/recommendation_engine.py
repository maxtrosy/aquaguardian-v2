from typing import Dict, List, Optional

# --------------------------------------------------
# MOTOR DE RECOMENDACIONES (REACTIVO + PREDICTIVO)
# --------------------------------------------------

def generate_recommendations(
    severity: str,
    system_state: str,
    trend: str = "STABLE",
    risk_level: str = "LOW",
    ammonia: Optional[float] = None,
    nitrite: Optional[float] = None,
) -> Dict:
    """
    Genera recomendaciones operativas combinando:
    - severidad actual
    - estado del sistema
    - tendencia predictiva
    - riesgo bioquímico (NH₃ / NO₂⁻)
    """

    recommendations: List[str] = []
    priority = "LOW"

    # --------------------------------------------------
    # BASE: ESTADO ACTUAL
    # --------------------------------------------------
    if system_state == "CRITICAL":
        priority = "HIGH"
        recommendations.append(
            "Activar protocolo de emergencia y verificar oxigenación inmediata"
        )

    elif system_state == "ALERT":
        priority = "MEDIUM"
        recommendations.append(
            "Inspeccionar parámetros críticos y preparar acciones correctivas"
        )

    elif system_state == "OBSERVATION":
        recommendations.append(
            "Incrementar frecuencia de monitoreo del estanque"
        )

    # --------------------------------------------------
    # AJUSTE POR SEVERIDAD
    # --------------------------------------------------
    if severity == "HIGH":
        priority = "HIGH"
        recommendations.append(
            "Revisar sistemas de aireación y calidad del agua"
        )

    elif severity == "MEDIUM":
        priority = max(priority, "MEDIUM", key=_priority)
        recommendations.append(
            "Evaluar posibles causas de estrés en los peces"
        )

    # --------------------------------------------------
    # 🔮 AJUSTE PREDICTIVO
    # --------------------------------------------------
    if trend == "DETERIORATING":
        if risk_level == "HIGH":
            priority = "HIGH"
            recommendations.extend([
                "Riesgo anticipado: iniciar acciones preventivas antes de evento crítico",
                "Verificar disponibilidad de oxígeno y planes de contingencia"
            ])

        elif risk_level == "MEDIUM":
            priority = max(priority, "MEDIUM", key=_priority)
            recommendations.append(
                "Tendencia negativa detectada: aumentar vigilancia y preparación"
            )

    # --------------------------------------------------
    # 🧪 AJUSTE BIOGEOQUÍMICO
    # --------------------------------------------------
    if ammonia is not None:
        if ammonia >= 0.30:
            priority = "HIGH"
            recommendations.append(
                "Concentración peligrosa de amoníaco: reducir carga orgánica y revisar biofiltros"
            )
        elif ammonia >= 0.15:
            recommendations.append(
                "Incremento de amoníaco: monitorear metabolismo y alimentación"
            )

    if nitrite is not None:
        if nitrite >= 0.30:
            priority = "HIGH"
            recommendations.append(
                "Nivel crítico de nitritos: acción inmediata para evitar intoxicación"
            )
        elif nitrite >= 0.15:
            recommendations.append(
                "Incremento de nitritos: evaluar nitrificación y oxigenación"
            )

    # --------------------------------------------------
    # ESTADO ESTABLE
    # --------------------------------------------------
    if not recommendations:
        recommendations.append("Continuar monitoreo automático")

    return {
        "recommendations": _unique(recommendations),
        "recommendation_priority": priority,
        "alert_level": _map_priority_to_alert(priority),
        "risk_score": _map_priority_to_risk(priority),
        "alert_reason": _build_reason(
            severity, system_state, trend, risk_level, ammonia, nitrite
        )
    }


# --------------------------------------------------
# UTILIDADES INTERNAS
# --------------------------------------------------

def _priority(level: str) -> int:
    return {
        "LOW": 0,
        "MEDIUM": 1,
        "HIGH": 2
    }.get(level, 0)


def _map_priority_to_alert(priority: str) -> str:
    return {
        "LOW": "NONE",
        "MEDIUM": "WARNING",
        "HIGH": "ALERT"
    }.get(priority, "NONE")


def _map_priority_to_risk(priority: str) -> int:
    return {
        "LOW": 0,
        "MEDIUM": 40,
        "HIGH": 80
    }.get(priority, 0)


def _build_reason(
    severity: str,
    system_state: str,
    trend: str,
    risk_level: str,
    ammonia: Optional[float],
    nitrite: Optional[float]
) -> str:
    reasons = []

    if severity != "NONE":
        reasons.append(f"Severidad actual {severity}")

    if system_state not in ("NORMAL", "NONE"):
        reasons.append(f"Estado del sistema {system_state}")

    if trend == "DETERIORATING":
        reasons.append("Tendencia predictiva negativa")

    if ammonia is not None:
        reasons.append("Factor amoníaco considerado")

    if nitrite is not None:
        reasons.append("Factor nitritos considerado")

    return "; ".join(reasons) if reasons else "Condiciones operativas estables"


def _unique(items: List[str]) -> List[str]:
    seen = set()
    result = []
    for i in items:
        if i not in seen:
            seen.add(i)
            result.append(i)
    return result
