from datetime import datetime, timedelta, timezone
from typing import List, Dict

# ==================================================
# CONFIGURACIÓN
# ==================================================

LOOKBACK_HOURS = 24

# ==================================================
# CLASIFICADOR DE ESTADO GLOBAL
# ==================================================

def classify_event_from_alerts(alerts: List[Dict]) -> str:
    """
    Determina el estado global del sistema AquaGuardian
    a partir de las alertas generadas en las últimas 24 horas.

    Estados posibles:
    - NORMAL
    - OBSERVATION
    - ALERT
    - CRITICAL

    Este módulo:
    - NO calcula riesgo numérico
    - NO evalúa severidad física
    - NO reemplaza al alert_engine
    """

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=LOOKBACK_HOURS)

    # --------------------------------------------------
    # 1️⃣ Filtrar alertas válidas y recientes
    # --------------------------------------------------
    recent_alerts: list[Dict] = []

    for alert in alerts:
        ts = alert.get("timestamp")
        if ts is None:
            continue

        # Blindaje contra timestamps naive
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)

        if ts >= cutoff:
            recent_alerts.append(alert)

    # --------------------------------------------------
    # 2️⃣ Sin alertas → sistema estable
    # --------------------------------------------------
    if not recent_alerts:
        return "NORMAL"

    # --------------------------------------------------
    # 3️⃣ Conteo de severidades
    # --------------------------------------------------
    high_count = sum(
        1 for a in recent_alerts
        if a.get("severity") == "HIGH"
    )

    medium_count = sum(
        1 for a in recent_alerts
        if a.get("severity") == "MEDIUM"
    )

    # --------------------------------------------------
    # 4️⃣ Señales bioquímicas persistentes (v4)
    # --------------------------------------------------
    ammonia_flags = sum(
        1 for a in recent_alerts
        if a.get("ammonia_flag") is True
    )

    nitrite_flags = sum(
        1 for a in recent_alerts
        if a.get("nitrite_flag") is True
    )

    # --------------------------------------------------
    # 5️⃣ Lógica de estados (macro)
    # --------------------------------------------------

    # 🔴 CRITICAL:
    # - múltiples eventos HIGH
    # - persistencia bioquímica severa
    if high_count >= 3 or (ammonia_flags + nitrite_flags) >= 3:
        return "CRITICAL"

    # 🟠 ALERT:
    # - al menos un HIGH
    # - o combinación de señales químicas
    if high_count >= 1 or (ammonia_flags >= 1 and nitrite_flags >= 1):
        return "ALERT"

    # 🟡 OBSERVATION:
    # - repetición de MEDIUM
    # - o señal bioquímica aislada
    if medium_count >= 2 or ammonia_flags >= 1 or nitrite_flags >= 1:
        return "OBSERVATION"

    # 🟢 NORMAL:
    return "NORMAL"
