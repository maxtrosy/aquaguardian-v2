import { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import { Droplet, Thermometer, Activity, Waves, CheckCircle, TriangleAlert } from "lucide-react";

import { getPondStatus, getPondHistory, type StatusResponse, type HistoryRow } from "../../services/pondService";

type ParameterStatus = "optimal" | "warning" | "critical";

function clamp(n: number, a: number, b: number) {
  return Math.max(a, Math.min(b, n));
}

// score 0..100 (simple heurística para UI)
function scoreInRange(value: number, optimal: [number, number], warnPad = 0.5) {
  const [lo, hi] = optimal;
  if (value >= lo && value <= hi) return 100;
  // cerca del rango => 70..99
  if (value >= lo - warnPad && value <= hi + warnPad) {
    const dist = value < lo ? lo - value : value - hi;
    return clamp(100 - dist * 60, 70, 99);
  }
  // fuera => 0..69
  const dist = value < lo ? lo - value : value - hi;
  return clamp(70 - dist * 35, 0, 69);
}

function getParameterStatus(value: number, optimal: [number, number]) : ParameterStatus {
  const [lo, hi] = optimal;
  if (value >= lo && value <= hi) return "optimal";
  if (value < lo - 1 || value > hi + 1) return "critical";
  return "warning";
}

function sinceText(iso: string) {
  const t = new Date(iso).getTime();
  const now = Date.now();
  const diffSec = Math.max(0, Math.floor((now - t) / 1000));
  if (diffSec < 60) return `Hace ${diffSec}s`;
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `Hace ${diffMin} min`;
  const diffHr = Math.floor(diffMin / 60);
  return `Hace ${diffHr} h`;
}

const severityBadge = (sev?: string) => {
  const s = (sev || "").toUpperCase();
  if (s === "HIGH" || s === "CRITICAL") return { text: "Crítico", cls: "bg-red-50 border-red-200 text-red-700", icon: TriangleAlert };
  if (s === "MEDIUM" || s === "ALERT") return { text: "Observación", cls: "bg-yellow-50 border-yellow-200 text-yellow-700", icon: TriangleAlert };
  if (s === "LOW" || s === "NORMAL" || s === "NONE") return { text: "Normal", cls: "bg-green-50 border-green-200 text-green-700", icon: CheckCircle };
  return { text: s || "—", cls: "bg-gray-50 border-gray-200 text-gray-700", icon: Activity };
};

export function PondStatusTab({ pondId }: { pondId: string }) {
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [history, setHistory] = useState<HistoryRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!pondId) return;

    let alive = true;

    async function load(initial = false) {
      try {
        if (initial) setLoading(true);
        setErr(null);

        const s = await getPondStatus(pondId);
        if (!alive) return;
        setStatus(s);

        // para “sensores online” + mensajes automáticos con más contexto
        const h = await getPondHistory(pondId, 50);
        if (!alive) return;
        setHistory(Array.isArray(h) ? h : []);
      } catch (e: any) {
        if (!alive) return;
        setErr(e?.response?.data?.detail || e?.message || "Error consultando el backend");
        setStatus(null);
        setHistory([]);
      } finally {
        if (!alive) return;
        if (initial) setLoading(false);
      }
    }

    load(true);
    const t = setInterval(() => load(false), 5000);

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [pondId]);

  const latest = status;

  const parameters = useMemo(() => {
    if (!latest) return [];
    return [
      { label: "Nivel de pH", value: latest.ph, max: 10, optimal: [6.5, 7.5] as [number, number], color: "#F1C40F", unit: "" },
      { label: "Temperatura", value: latest.temperature, max: 35, optimal: [24, 28] as [number, number], color: "#2ECC71", unit: "°C" },
      { label: "Oxígeno Disuelto", value: latest.oxygen, max: 12, optimal: [5.0, 8.5] as [number, number], color: latest.oxygen < 4.5 ? "#E74C3C" : "#3FA9F5", unit: "mg/L" },
      { label: "Turbidez", value: latest.turbidity, max: 120, optimal: [0, 35] as [number, number], color: latest.turbidity > 35 ? "#F1C40F" : "#3FA9F5", unit: "NTU" },
    ];
  }, [latest]);

  const healthIndicators = useMemo(() => {
    if (!latest) return [];

    // Agua: promedio pH + turbidez + oxígeno
    const sPH = scoreInRange(latest.ph, [6.5, 7.5]);
    const sTurb = scoreInRange(latest.turbidity, [0, 35], 10);
    const sOxy = scoreInRange(latest.oxygen, [5.0, 8.5], 0.8);
    const waterHealth = Math.round((sPH + sTurb + sOxy) / 3);

    // Riesgo: usa risk_value si viene, si no deriva de risk_level/severity
    const rv = latest.risk_value;
    const riskPercent =
      typeof rv === "number"
        ? Math.round(clamp(rv * 100, 0, 100))
        : (() => {
            const rl = (latest.risk_level || "").toUpperCase();
            if (rl === "CRITICAL") return 90;
            if (rl === "ALERT") return 75;
            if (rl === "MEDIUM") return 55;
            if (rl === "LOW") return 35;
            if (rl === "NORMAL") return 25;
            return 30;
          })();

    // Estabilidad térmica: si hay historial, mide variación
    let thermalStability = 80;
    if (history.length >= 5) {
      const temps = history.map((x) => x.temperature).filter((n) => Number.isFinite(n));
      const maxT = Math.max(...temps);
      const minT = Math.min(...temps);
      const range = maxT - minT; // °C
      thermalStability = Math.round(clamp(100 - range * 18, 0, 100));
    } else {
      thermalStability = Math.round(scoreInRange(latest.temperature, [24, 28], 1.5));
    }

    // Calidad oxígeno: directo
    const oxygenQuality = Math.round(sOxy);

    const riskColor = riskPercent >= 75 ? "#E74C3C" : riskPercent >= 50 ? "#F1C40F" : "#2ECC71";
    const waterColor = waterHealth >= 75 ? "#2ECC71" : waterHealth >= 50 ? "#F1C40F" : "#E74C3C";
    const tempColor = thermalStability >= 75 ? "#2ECC71" : thermalStability >= 50 ? "#F1C40F" : "#E74C3C";
    const oxyColor = oxygenQuality >= 75 ? "#2ECC71" : oxygenQuality >= 50 ? "#F1C40F" : "#E74C3C";

    return [
      { label: "Salud General del Agua", value: waterHealth, color: waterColor, icon: Droplet },
      { label: "Nivel de Riesgo", value: riskPercent, color: riskColor, icon: TriangleAlert },
      { label: "Estabilidad Térmica", value: thermalStability, color: tempColor, icon: Thermometer },
      { label: "Calidad del Oxígeno", value: oxygenQuality, color: oxyColor, icon: Activity },
    ];
  }, [latest, history]);

  const diagnosis = useMemo(() => {
    if (!latest) return null;

    const sev = severityBadge(latest.severity);
    const reason = (latest.alert_reason || "").trim();
    const recs = Array.isArray(latest.recommendations) ? latest.recommendations : [];

    // mensajes automáticos “realistas” basados en lecturas
    const msgs: { type: "red" | "yellow" | "blue"; text: string }[] = [];

    if (latest.oxygen < 4.5) msgs.push({ type: "red", text: "Oxígeno disuelto bajo. Requiere acción inmediata." });
    if (latest.ph < 6.5 || latest.ph > 8.5) msgs.push({ type: "yellow", text: "pH fuera del rango óptimo. Monitorear y corregir gradualmente." });
    if (latest.turbidity > 35) msgs.push({ type: "yellow", text: "Turbidez elevada. Revisar sólidos/filtración y manejo de fondo." });
    if (latest.temperature >= 24 && latest.temperature <= 28) msgs.push({ type: "blue", text: "Temperatura dentro de parámetros normales para operación estable." });

    // si backend ya manda razón/recomendaciones, preferir eso arriba
    const mainText =
      reason ||
      (recs.length ? recs.join(" ") : "Sin diagnóstico textual disponible desde el backend.");

    return { sev, mainText, msgs, recs };
  }, [latest]);

  if (!pondId) return <div className="text-sm text-gray-600">Selecciona un estanque.</div>;
  if (loading) return <div className="text-sm text-gray-600">Cargando datos de {pondId}...</div>;
  if (err) return <div className="text-sm text-red-600">❌ {err}</div>;
  if (!latest) return <div className="text-sm text-gray-600">No hay datos para {pondId}.</div>;

  const sev = severityBadge(latest.severity);
  const SevIcon = sev.icon;

  // “sensores online”: si hay valores numéricos
  const sensorsOnline = [
    latest.temperature,
    latest.ph,
    latest.oxygen,
    latest.turbidity,
    latest.nitrite ?? 0,
    latest.ammonia ?? 0,
  ].filter((v) => Number.isFinite(Number(v))).length;

  return (
    <div className="space-y-6">
      {/* Health Indicators */}
      <div>
        <h3 className="text-lg text-gray-900 mb-4 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full"></div>
          Indicadores Principales
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {healthIndicators.map((indicator, index) => {
            const Icon = indicator.icon;
            return (
              <motion.div
                key={indicator.label}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
                className="bg-white rounded-xl p-6 shadow-lg border border-gray-200"
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="p-2.5 rounded-lg" style={{ backgroundColor: `${indicator.color}20` }}>
                    <Icon className="w-5 h-5" style={{ color: indicator.color }} />
                  </div>
                  <span className="text-3xl" style={{ color: indicator.color }}>
                    {indicator.value}%
                  </span>
                </div>

                <p className="text-sm text-gray-600">{indicator.label}</p>

                <div className="mt-3 h-2 bg-gray-200 rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${indicator.value}%` }}
                    transition={{ duration: 1, delay: index * 0.1 + 0.3 }}
                    className="h-full rounded-full"
                    style={{ backgroundColor: indicator.color }}
                  />
                </div>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* Detailed Parameters */}
      <div className="bg-white rounded-xl p-6 shadow-lg border border-gray-200">
        <h3 className="text-lg text-gray-900 mb-6 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full"></div>
          Parámetros Detallados
        </h3>

        <div className="space-y-6">
          {parameters.map((param, index) => {
            const percentage = (param.value / param.max) * 100;
            const statusP = getParameterStatus(param.value, param.optimal);
            const optimalStart = (param.optimal[0] / param.max) * 100;
            const optimalEnd = (param.optimal[1] / param.max) * 100;

            return (
              <motion.div
                key={param.label}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-gray-700">{param.label}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-sm" style={{ color: param.color }}>
                      {param.value.toFixed(2)} {param.unit}
                    </span>
                    <span className="text-xs text-gray-500">
                      / {param.max} {param.unit}
                    </span>
                  </div>
                </div>

                <div className="relative h-8 bg-gray-100 rounded-lg overflow-hidden">
                  <div
                    className="absolute h-full bg-green-100 border-l-2 border-r-2 border-green-300"
                    style={{
                      left: `${optimalStart}%`,
                      width: `${Math.max(0, optimalEnd - optimalStart)}%`,
                    }}
                  />

                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${clamp(percentage, 0, 100)}%` }}
                    transition={{ duration: 1, delay: index * 0.1 + 0.3 }}
                    className="relative h-full flex items-center justify-end pr-2"
                    style={{ backgroundColor: param.color }}
                  >
                    <span className="text-xs text-white font-semibold">{param.value.toFixed(2)}</span>
                  </motion.div>
                </div>

                <div className="flex items-center justify-between mt-1">
                  <span className="text-xs text-gray-500">
                    Rango óptimo: {param.optimal[0]} - {param.optimal[1]} {param.unit}
                  </span>

                  {statusP === "optimal" && (
                    <span className="text-xs text-[#2ECC71] flex items-center gap-1">
                      <CheckCircle className="w-3 h-3" />
                      Óptimo
                    </span>
                  )}
                  {statusP === "warning" && (
                    <span className="text-xs text-[#F1C40F] flex items-center gap-1">
                      <TriangleAlert className="w-3 h-3" />
                      Observación
                    </span>
                  )}
                  {statusP === "critical" && (
                    <span className="text-xs text-[#E74C3C] flex items-center gap-1">
                      <TriangleAlert className="w-3 h-3" />
                      Crítico
                    </span>
                  )}
                </div>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* AI Diagnosis (real) */}
      <div className="bg-white rounded-xl p-6 shadow-lg border border-gray-200">
        <h3 className="text-lg text-gray-900 mb-4 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full"></div>
          Diagnóstico IA
        </h3>

        <div className="space-y-4">
          <div className={`p-4 border-2 rounded-lg ${sev.cls}`}>
            <div className="flex items-center gap-3 mb-2">
              <SevIcon className="w-5 h-5" />
              <span className="font-medium">
                {sev.text} · Estado: <b>{latest.system_state}</b> · Alert: <b>{latest.alert_level}</b>
              </span>
            </div>

            <p className="text-sm leading-relaxed">
              {diagnosis?.mainText || "Sin diagnóstico textual."}
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500 uppercase mb-2">Estado de Sensores</p>
              <div className="flex items-center gap-2">
                <CheckCircle className="w-5 h-5 text-[#2ECC71]" />
                <span className="text-sm text-gray-900">{sensorsOnline}/6 Sensores Online</span>
              </div>
            </div>

            <div className="p-4 bg-gray-50 rounded-lg">
              <p className="text-xs text-gray-500 uppercase mb-2">Última Sincronización</p>
              <div className="flex items-center gap-2">
                <CheckCircle className="w-5 h-5 text-[#2ECC71]" />
                <span className="text-sm text-gray-900">{sinceText(latest.timestamp)}</span>
              </div>
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-xs text-gray-500 uppercase">Mensajes Automáticos</p>

            <div className="space-y-2">
              {(diagnosis?.msgs?.length ? diagnosis.msgs : [{ type: "blue", text: "Sin mensajes automáticos por ahora." }]).map(
                (m, idx) => {
                  const box =
                    m.type === "red"
                      ? "bg-red-50 border-red-200 text-red-700"
                      : m.type === "yellow"
                      ? "bg-yellow-50 border-yellow-200 text-yellow-700"
                      : "bg-blue-50 border-blue-200 text-blue-700";

                  const Icon = m.type === "blue" ? Activity : TriangleAlert;

                  return (
                    <div key={idx} className={`flex items-start gap-2 p-3 border rounded-lg ${box}`}>
                      <Icon className="w-4 h-4 mt-0.5" />
                      <p className="text-sm">{m.text}</p>
                    </div>
                  );
                }
              )}

              {Array.isArray(latest.recommendations) && latest.recommendations.length > 0 && (
                <div className="p-3 bg-gray-50 border border-gray-200 rounded-lg">
                  <p className="text-xs text-gray-500 uppercase mb-2">Recomendaciones</p>
                  <ul className="list-disc pl-5 text-sm text-gray-700 space-y-1">
                    {latest.recommendations.slice(0, 6).map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
