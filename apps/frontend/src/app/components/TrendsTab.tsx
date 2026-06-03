import { useEffect, useMemo, useState, memo } from "react";
import { motion } from "motion/react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Area,
  ComposedChart,
} from "recharts";
import { Calendar, Download } from "lucide-react";
import type { ReactNode } from "react";

import { getPondHistory } from "../../services/pondService";

type TimeRange = "24h" | "7d" | "30d";

const TIME_RANGES = [
  { id: "24h", label: "24 Horas" },
  { id: "7d", label: "7 Días" },
  { id: "30d", label: "30 Días" },
] as const;

const TOOLTIP_STYLE = {
  backgroundColor: "#fff",
  border: "1px solid #E5E7EB",
  borderRadius: "8px",
  boxShadow: "0 4px 12px rgba(0, 0, 0, 0.1)",
} as const;

const AXIS_STYLE = { fontSize: "12px" } as const;

// (mismo shape que tu backend /history)
type HistoryRow = {
  timestamp: string;
  temperature: number;
  ph: number;
  oxygen: number;
  turbidity: number;
  nitrite?: number | null;
  ammonia?: number | null;
  hour_sin?: number;
  hour_cos?: number;
};

type TrendRow = {
  time: string;
  ph: number;
  phMin: number;
  phMax: number;
  temperature: number;
  tempMin: number;
  tempMax: number;
  oxygen: number;
  oxygenMin: number;
  turbidity: number;
  ammonia: number;
  nitrite: number;
};

const DEFAULT_BANDS = {
  phMin: 6.5,
  phMax: 7.5,
  tempMin: 24,
  tempMax: 26,
  oxygenMin: 4.5,
};

// ✅ Traemos bastante y el ajuste REAL lo hacemos filtrando por timestamp
function limitForRange(_r: TimeRange) {
  return 2000;
}

function formatTime(ts: string, range: TimeRange) {
  const d = new Date(ts);
  if (range === "24h") {
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }
  return d.toLocaleDateString([], { month: "2-digit", day: "2-digit" });
}

// ✅ Fecha de corte para cada rango
function cutoffDate(range: TimeRange) {
  const now = new Date();
  const ms =
    range === "24h"
      ? 24 * 60 * 60 * 1000
      : range === "7d"
      ? 7 * 24 * 60 * 60 * 1000
      : 30 * 24 * 60 * 60 * 1000;

  return new Date(now.getTime() - ms);
}

// ✅ Filtra por tiempo real (24h/7d/30d)
function filterHistoryByRange(history: HistoryRow[], range: TimeRange) {
  const cut = cutoffDate(range).getTime();

  return history.filter((m) => {
    const t = new Date(m.timestamp).getTime();
    return Number.isFinite(t) && t >= cut;
  });
}

function historyToTrend(history: HistoryRow[], range: TimeRange): TrendRow[] {
  const sorted = [...history].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  );

  return sorted.map((m) => ({
    time: formatTime(m.timestamp, range),
    ph: Number(m.ph),
    phMin: DEFAULT_BANDS.phMin,
    phMax: DEFAULT_BANDS.phMax,
    temperature: Number(m.temperature),
    tempMin: DEFAULT_BANDS.tempMin,
    tempMax: DEFAULT_BANDS.tempMax,
    oxygen: Number(m.oxygen),
    oxygenMin: DEFAULT_BANDS.oxygenMin,
    turbidity: Number(m.turbidity),
    ammonia: Number(m.ammonia ?? 0),
    nitrite: Number(m.nitrite ?? 0),
  }));
}

const ChartCard = memo(function ChartCard({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="bg-white rounded-xl p-6 shadow-lg border border-gray-200"
    >
      <h3 className="text-lg text-gray-900 mb-4 flex items-center gap-2">
        <div className="w-1 h-6 bg-[#3FA9F5] rounded-full" />
        {title}
      </h3>
      {children}
    </motion.div>
  );
});

type TrendsTabProps = {
  pondId: string;
};

export function TrendsTab({ pondId }: TrendsTabProps) {
  const [timeRange, setTimeRange] = useState<TimeRange>("7d");

  const [history, setHistory] = useState<HistoryRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;

    async function load() {
      if (!pondId) {
        setHistory([]);
        setErrMsg(null);
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setErrMsg(null);

        const limit = limitForRange(timeRange);

        // ✅ GET /history/{pondId}?limit=...
        const h = await getPondHistory(pondId, limit);

        if (!alive) return;
        setHistory(Array.isArray(h) ? (h as HistoryRow[]) : []);
      } catch (e: any) {
        if (!alive) return;
        setHistory([]);
        setErrMsg(
          e?.response?.data?.detail || e?.message || "Error consultando historial"
        );
      } finally {
        if (!alive) return;
        setLoading(false);
      }
    }

    load();

    return () => {
      alive = false;
    };
  }, [pondId, timeRange]);

  // ✅ Aquí se hace el ajuste correcto por rango de fechas
  const data = useMemo(() => {
    const filtered = filterHistoryByRange(history, timeRange);
    return historyToTrend(filtered, timeRange);
  }, [history, timeRange]);

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-200 flex items-center justify-between">
        <div className="flex gap-2">
          {TIME_RANGES.map((range) => (
            <button
              key={range.id}
              type="button"
              onClick={() => setTimeRange(range.id)}
              className={`px-4 py-2 rounded-lg text-sm transition-all ${
                timeRange === range.id
                  ? "bg-[#3FA9F5] text-white shadow-md"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              {range.label}
            </button>
          ))}
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors flex items-center gap-2"
          >
            <Calendar className="w-4 h-4" />
            Personalizar
          </button>

          <button
            type="button"
            className="px-4 py-2 bg-[#2ECC71] text-white rounded-lg hover:bg-[#27AE60] transition-colors flex items-center gap-2"
            onClick={() => {
              const header = Object.keys(data[0] ?? {}).join(",");
              const rows = data.map((r) => Object.values(r).join(","));
              const csv = [header, ...rows].join("\n");
              const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
              const url = URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = `trends_${pondId}_${timeRange}.csv`;
              a.click();
              URL.revokeObjectURL(url);
            }}
            disabled={!data.length}
          >
            <Download className="w-4 h-4" />
            Exportar
          </button>
        </div>
      </div>

      {!pondId && (
        <div className="text-sm text-gray-600">
          Selecciona un estanque para ver tendencias.
        </div>
      )}

      {pondId && loading && (
        <div className="text-sm text-gray-600">
          Cargando tendencias ({pondId})…
        </div>
      )}

      {pondId && errMsg && (
        <div className="text-sm text-red-600">
          ❌ {errMsg} (pond: <b>{pondId}</b>)
        </div>
      )}

      {/* pH Chart */}
      <ChartCard title="pH del Agua">
        <ResponsiveContainer width="100%" height={250}>
          <ComposedChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
            <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
            <YAxis domain={[5.5, 8.5]} stroke="#6B7280" style={AXIS_STYLE} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Legend />
            <Area
              type="monotone"
              dataKey="phMax"
              fill="#2ECC71"
              fillOpacity={0.1}
              stroke="none"
              name="Rango Óptimo"
            />
            <Area
              type="monotone"
              dataKey="phMin"
              fill="#fff"
              fillOpacity={1}
              stroke="none"
            />
            <Line
              type="monotone"
              dataKey="ph"
              stroke="#3FA9F5"
              strokeWidth={3}
              dot={false}
              name="pH Actual"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* Temperature Chart */}
      <ChartCard title="Temperatura del Agua">
        <ResponsiveContainer width="100%" height={250}>
          <ComposedChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
            <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
            <YAxis domain={[20, 30]} stroke="#6B7280" style={AXIS_STYLE} />
            <Tooltip contentStyle={TOOLTIP_STYLE} />
            <Legend />
            <Area
              type="monotone"
              dataKey="tempMax"
              fill="#F1C40F"
              fillOpacity={0.1}
              stroke="none"
              name="Rango Óptimo (24-26°C)"
            />
            <Area
              type="monotone"
              dataKey="tempMin"
              fill="#fff"
              fillOpacity={1}
              stroke="none"
            />
            <Line
              type="monotone"
              dataKey="temperature"
              stroke="#F1C40F"
              strokeWidth={3}
              dot={false}
              name="Temperatura (°C)"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </ChartCard>

      {/* Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ChartCard title="Oxígeno Disuelto">
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
              <YAxis stroke="#6B7280" style={AXIS_STYLE} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Line
                type="monotone"
                dataKey="oxygen"
                stroke="#3FA9F5"
                strokeWidth={2.5}
                dot={false}
                name="O₂ (mg/L)"
              />
              <Line
                type="monotone"
                dataKey="oxygenMin"
                stroke="#2ECC71"
                strokeWidth={1.5}
                strokeDasharray="5 5"
                dot={false}
                name="Mínimo"
              />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Turbidez">
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
              <YAxis stroke="#6B7280" style={AXIS_STYLE} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Line
                type="monotone"
                dataKey="turbidity"
                stroke="#F1C40F"
                strokeWidth={2.5}
                dot={false}
                name="NTU"
              />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Ammonia (NH₃)">
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
              <YAxis stroke="#6B7280" style={AXIS_STYLE} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Line
                type="monotone"
                dataKey="ammonia"
                stroke="#E74C3C"
                strokeWidth={2.5}
                dot={false}
                name="mg/L"
              />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        <ChartCard title="Nitrite (NO₂)">
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
              <YAxis stroke="#6B7280" style={AXIS_STYLE} />
              <Tooltip contentStyle={TOOLTIP_STYLE} />
              <Line
                type="monotone"
                dataKey="nitrite"
                stroke="#9B59B6"
                strokeWidth={2.5}
                dot={false}
                name="mg/L"
              />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
}
