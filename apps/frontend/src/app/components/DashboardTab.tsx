import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  TriangleAlert,
  Droplet,
  Thermometer,
  Waves,
  Gauge,
} from "lucide-react";
import { StatusCard } from "./StatusCard";
import { AIRiskGauge } from "./AIRiskGauge";
import { SensorCard } from "./SensorCard";
import { TrendChart } from "./TrendChart";
import { AIExplanation } from "./AIExplanation";

import {
  getPondStatus,
  getPondHistory,
  type StatusResponse,
  type HistoryRow,
} from "../../services/pondService";

type Measurement = HistoryRow;

function clamp(n: number, min: number, max: number) {
  return Math.max(min, Math.min(max, n));
}

function safeNum(v: unknown, fallback = 0) {
  const n = typeof v === "number" ? v : Number(v);
  return Number.isFinite(n) ? n : fallback;
}

function pctChange(series: number[]) {
  if (!series || series.length < 2) return 0;
  const first = series[0];
  const last = series[series.length - 1];
  if (!Number.isFinite(first) || first === 0) return 0;
  return ((last - first) / first) * 100;
}

function toTimeLabel(ts: string) {
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return "--:--";
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function humanDateTime(ts: string) {
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return "-";
  return d.toLocaleString();
}

function statusCardTone(value: string | undefined | null) {
  const v = String(value ?? "").toUpperCase();
  if (v.includes("CRIT") || v.includes("ALERT")) return "alert" as const;
  if (v.includes("WARN") || v.includes("RISK") || v.includes("WARM")) return "warning" as const;
  return "normal" as const;
}

// ✅ recibe pondId desde el padre
export function DashboardTab({ pondId }: { pondId: string }) {
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [history, setHistory] = useState<Measurement[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);

  // evita re-renders tontos / peticiones repetidas si timestamp no cambia
  const lastStatusTsRef = useRef<string | null>(null);
  const reqSeqRef = useRef(0); // ✅ para ignorar respuestas tardías
  const selectedPondRef = useRef<string>("");

  useEffect(() => {
    if (!pondId) return;

    let alive = true;
    const mySeq = ++reqSeqRef.current;
    selectedPondRef.current = pondId;

    async function load(initial = false) {
      try {
        if (initial) setLoading(true);
        else setIsRefreshing(true);

        setErrMsg(null);

        const s = await getPondStatus(pondId);

        // ✅ si ya no aplica (pond cambió o hubo otra request), ignora
        if (!alive || mySeq !== reqSeqRef.current || selectedPondRef.current !== pondId) return;

        const statusChanged = lastStatusTsRef.current !== s.timestamp;
        lastStatusTsRef.current = s.timestamp;

        setStatus((prev) => (prev?.timestamp === s.timestamp ? prev : s));

        // solo baja history si:
        // - es carga inicial
        // - o llegó un status nuevo (timestamp cambió)
        if (initial || statusChanged) {
          const h = await getPondHistory(pondId, 200);

          if (!alive || mySeq !== reqSeqRef.current || selectedPondRef.current !== pondId) return;

          const next = Array.isArray(h) ? h : [];

          // ✅ asegura orden por timestamp asc
          next.sort(
            (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
          );

          const nextLastTs = next.at(-1)?.timestamp ?? null;

          setHistory((prev) => {
            const prevLastTs = prev.at(-1)?.timestamp ?? null;
            if (prevLastTs === nextLastTs) return prev;
            return next;
          });
        }
      } catch (e: any) {
        if (!alive || mySeq !== reqSeqRef.current) return;
        const msg =
          e?.response?.data?.detail ||
          e?.message ||
          "Error consultando el backend";
        setErrMsg(msg);
      } finally {
        if (!alive || mySeq !== reqSeqRef.current) return;
        setLoading(false);
        setIsRefreshing(false);
      }
    }

    // reset al cambiar pondId
    lastStatusTsRef.current = null;
    setStatus(null);
    setHistory([]);
    setErrMsg(null);
    setLoading(true);

    load(true);
    const t = setInterval(() => load(false), 5000);

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [pondId]);

  const trendData = useMemo(() => {
    if (!history.length) return [];
    return history.map((m) => ({
      time: toTimeLabel(m.timestamp),
      oxygen: safeNum(m.oxygen, 0),
      temperature: safeNum(m.temperature, 0),
      ph: safeNum(m.ph, 0),
    }));
  }, [history]);

  const oxygenHistory = useMemo(
    () => history.map((h) => safeNum(h.oxygen, 0)),
    [history]
  );
  const tempHistory = useMemo(
    () => history.map((h) => safeNum(h.temperature, 0)),
    [history]
  );
  const phHistory = useMemo(() => history.map((h) => safeNum(h.ph, 0)), [history]);
  const turbHistory = useMemo(
    () => history.map((h) => safeNum(h.turbidity, 0)),
    [history]
  );

  const latest = useMemo(() => {
    if (!history.length) return null;
    const last = history[history.length - 1];
    return {
      oxygen: safeNum(last.oxygen, 0),
      temperature: safeNum(last.temperature, 0),
      ph: safeNum(last.ph, 0),
      turbidity: safeNum(last.turbidity, 0),
      ts: last.timestamp,
    };
  }, [history]);

  // UI states
  if (!pondId) return <div className="text-sm text-gray-600">Selecciona un estanque.</div>;

  if (loading) {
    return (
      <div className="text-sm text-gray-600">
        Cargando datos de <b>{pondId}</b>...
      </div>
    );
  }

  if (errMsg) {
    return (
      <div className="text-sm text-red-600">
        ❌ {errMsg} (pond: <b>{pondId}</b>)
      </div>
    );
  }

  if (!status) {
    return (
      <div className="text-sm text-gray-700">
        ❌ No hay status del backend para <b>{pondId}</b>.
      </div>
    );
  }

  if (!latest || !trendData.length) {
    return (
      <div className="text-sm text-gray-700">
        ❌ No hay historial para <b>{pondId}</b>. Envía datos con <code>POST /data</code>.
      </div>
    );
  }

  // ✅ Explicación real desde backend (/status)
  const explanation =
    (status.alert_reason && status.alert_reason.trim()) ||
    (Array.isArray(status.recommendations) && status.recommendations.length
      ? status.recommendations.join(" • ")
      : `Estado: ${status.system_state}. Riesgo: ${status.risk_level}. Severidad: ${status.severity}.`);

  // ✅ números seguros para AIExplanation (evita NaN / undefined)
  const anomalyScore = safeNum(status.anomaly_score, 0);
  const threshold = safeNum(status.threshold, 0);
  const anomalyDetected = Boolean(status.is_anomaly);

  // ✅ confianza 0-100
  const confidencePct = clamp(Math.round(safeNum(status.risk_confidence, 0) * 100), 0, 100);

  // ✅ estatus sensores con umbrales razonables (ajústalos a tu modelo/tilapia)
  const oxygenStatus = latest.oxygen < 3 ? "critical" : latest.oxygen < 4.5 ? "warning" : "normal";
  const phStatus = latest.ph < 6.5 || latest.ph > 8.5 ? "warning" : "normal";
  const tempStatus = latest.temperature < 24 || latest.temperature > 32 ? "warning" : "normal";
  const turbStatus = latest.turbidity > 35 ? "warning" : "normal";

  return (
    <div className="space-y-6">
      {/* Header mini: última actualización */}
      <div className="flex items-center justify-between">
        <div className="text-sm text-gray-600">
          Última actualización: <b>{humanDateTime(status.timestamp)}</b>
        </div>
        <div className="text-xs text-gray-500">
          {isRefreshing ? "Actualizando…" : "En vivo"}
        </div>
      </div>

      {/* Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatusCard
          title="System State"
          value={status.system_state}
          status={statusCardTone(status.system_state)}
          icon={Activity}
        />
        <StatusCard
          title="Risk Level"
          value={status.risk_level}
          status={statusCardTone(status.risk_level)}
          icon={TriangleAlert}
        />
        <StatusCard
          title="Alert Level"
          value={status.alert_level}
          status={statusCardTone(status.alert_level)}
          icon={TriangleAlert}
        />
        <StatusCard
          title="Severity"
          value={status.severity}
          status={statusCardTone(status.severity)}
          icon={Gauge}
        />
      </div>

      {/* Risk + AI explanation */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <AIRiskGauge
            riskValue={safeNum(status.risk_value, 0)}
            riskLevel={status.risk_level}
            confidence={confidencePct}
          />
        </div>

        <div className="lg:col-span-1">
          <AIExplanation
            explanation={explanation}
            anomalyScore={anomalyScore}
            threshold={threshold}
            anomalyDetected={anomalyDetected}
          />
        </div>
      </div>

      {/* Sensors */}
      <div>
        <h3 className="text-lg text-gray-900 mb-4 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full" />
          Sensores Principales
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <SensorCard
            title="Oxígeno Disuelto"
            value={latest.oxygen}
            unit="mg/L"
            icon={Droplet}
            status={oxygenStatus}
            change={pctChange(oxygenHistory)}
            historicalData={oxygenHistory}
          />

          <SensorCard
            title="pH"
            value={latest.ph}
            unit=""
            icon={Activity}
            status={phStatus}
            change={pctChange(phHistory)}
            historicalData={phHistory}
          />

          <SensorCard
            title="Temperatura"
            value={latest.temperature}
            unit="°C"
            icon={Thermometer}
            status={tempStatus}
            change={pctChange(tempHistory)}
            historicalData={tempHistory}
          />

          <SensorCard
            title="Turbidez"
            value={latest.turbidity}
            unit="NTU"
            icon={Waves}
            status={turbStatus}
            change={pctChange(turbHistory)}
            historicalData={turbHistory}
          />
        </div>
      </div>

      {/* Trend */}
      <TrendChart data={trendData} />
    </div>
  );
}
