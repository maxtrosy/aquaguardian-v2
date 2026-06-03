from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional

# ==================================================
# CONFIGURACIÓN GLOBAL
# ==================================================

RISK_DECAY_HOURS = 24
MAX_RISK_SCORE = 100

# --------------------------------------------------
# PESOS BASE (REACTIVOS)
# --------------------------------------------------

SEVERITY_WEIGHTS = {
    "LOW": 0,
    "MEDIUM": 15,
    "HIGH": 30,
}

SYSTEM_STATE_WEIGHTS = {
    "NORMAL": 0,
    "OBSERVATION": 10,
    "ALERT": 20,
    "CRITICAL": 35,
}

# --------------------------------------------------
# PESOS PREDICTIVOS (LSTM / TENDENCIA)
# --------------------------------------------------

PREDICTIVE_WEIGHTS = {
    "LOW": 0,
    "MEDIUM": 15,
    "HIGH": 30,
}

# --------------------------------------------------
# PESOS BIOGEOQUÍMICOS (NH₃ / NO₂⁻)
# --------------------------------------------------

BIO_WEIGHTS = {
    "AMMONIA_HIGH": 25,
    "AMMONIA_MEDIUM": 15,
    "NITRITE_HIGH": 20,
    "NITRITE_MEDIUM": 10,
}

# ==================================================
# MOTOR DE ALERTAS AQUAGUARDIAN (v2)
# ==================================================

def evaluate_alerts(
    alerts_history: List[Dict],
    current_severity: str,
    system_state: str,
    *,
    trend: str = "STABLE",
    risk_level: str = "LOW",
    ammonia: Optional[float] = None,
    nitrite: Optional[float] = None,
) -> Dict:
    """
    Motor de decisión final de AquaGuardian (v2).

    Combina:
    - Señales reactivas (severidad y alertas históricas)
    - Estado global del sistema
    - Riesgo predictivo (LSTM)
    - Riesgo biogeoquímico (NH₃ / NO₂⁻)
    """

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=RISK_DECAY_HOURS)

    # --------------------------------------------------
    # 1️⃣ FILTRAR ALERTAS RECIENTES
    # --------------------------------------------------
    recent_alerts = []

    for alert in alerts_history:
        ts = alert.get("timestamp")
        if not ts:
            continue

        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)

        if ts >= cutoff:
            recent_alerts.append(alert)

    # --------------------------------------------------
    # 2️⃣ CÁLCULO DEL RISK SCORE
    # --------------------------------------------------
    risk_score = 0
    reasons: List[str] = []

    # -----------------------------
    # Severidad actual
    # -----------------------------
    sev_weight = SEVERITY_WEIGHTS.get(current_severity, 0)
    if sev_weight > 0:
        risk_score += sev_weight
        reasons.append(f"Evento actual de severidad {current_severity}")

    # -----------------------------
    # Persistencia temporal
    # -----------------------------
    if len(recent_alerts) >= 3:
        risk_score += 20
        reasons.append("Persistencia de eventos anómalos recientes")

    # -----------------------------
    # Severidades históricas
    # -----------------------------
    high_count = sum(1 for a in recent_alerts if a.get("severity") == "HIGH")
    medium_count = sum(1 for a in recent_alerts if a.get("severity") == "MEDIUM")

    if high_count >= 2:
        risk_score += 20
        reasons.append("Repetición de eventos de alta severidad")
    elif medium_count >= 2:
        risk_score += 10
        reasons.append("Repetición de eventos de severidad media")

    # -----------------------------
    # Estado global del sistema
    # -----------------------------
    state_weight = SYSTEM_STATE_WEIGHTS.get(system_state, 0)
    if state_weight > 0:
        risk_score += state_weight
        reasons.append(f"Sistema en estado {system_state}")

    # --------------------------------------------------
    # 🔮 AJUSTE PREDICTIVO (LSTM)
    # --------------------------------------------------
    if trend == "DETERIORATING":
        pred_weight = PREDICTIVE_WEIGHTS.get(risk_level, 0)
        if pred_weight > 0:
            risk_score += pred_weight
            reasons.append(
                f"Modelo predictivo indica riesgo {risk_level} con tendencia negativa"
            )

    # --------------------------------------------------
    # 🧪 AJUSTE BIOGEOQUÍMICO
    # --------------------------------------------------
    if ammonia is not None:
        if ammonia >= 0.30:
            risk_score += BIO_WEIGHTS["AMMONIA_HIGH"]
            reasons.append("Concentración alta de nitrógeno amoniacal (NH₃)")
        elif ammonia >= 0.15:
            risk_score += BIO_WEIGHTS["AMMONIA_MEDIUM"]
            reasons.append("Incremento moderado de nitrógeno amoniacal")

    if nitrite is not None:
        if nitrite >= 0.30:
            risk_score += BIO_WEIGHTS["NITRITE_HIGH"]
            reasons.append("Concentración alta de nitritos (NO₂⁻)")
        elif nitrite >= 0.15:
            risk_score += BIO_WEIGHTS["NITRITE_MEDIUM"]
            reasons.append("Incremento moderado de nitritos")

    # --------------------------------------------------
    # 3️⃣ NORMALIZACIÓN
    # --------------------------------------------------
    risk_score = min(risk_score, MAX_RISK_SCORE)

    # --------------------------------------------------
    # 4️⃣ NIVEL DE ALERTA FINAL
    # --------------------------------------------------
    if risk_score < 25:
        alert_level = "NONE"
    elif risk_score < 50:
        alert_level = "WARNING"
    elif risk_score < 75:
        alert_level = "ALERT"
    else:
        alert_level = "CRITICAL"

    # --------------------------------------------------
    # 5️⃣ EXPLICABILIDAD
    # --------------------------------------------------
    if not reasons:
        alert_reason = "Condiciones operativas estables"
    else:
        alert_reason = "; ".join(reasons)

    return {
        "alert_level": alert_level,
        "risk_score": risk_score,
        "alert_reason": alert_reason,
    }
