import React, { memo, useCallback, useEffect, useMemo, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { motion } from "motion/react";

import { getPondHistory } from "../../services/pondService";
import { dateToMillis, formatChartDate, formatChartTime } from "../../utils/date";

type TimeRange = "24h" | "7d" | "30d";

export type TrendPoint = {
  time: string; // ej: "12:40" o "01/02"
  oxygen?: number;
  temperature?: number;
  ph?: number;
};

interface TrendChartProps {
  // ✅ viene del selector del Header (estado global del padre)
  pondId: string;
}

const TIME_RANGES = [
  { id: "24h", label: "24 Horas" },
  { id: "7d", label: "7 Días" },
  { id: "30d", label: "30 Días" },
] as const;

const AXIS_STYLE = { fontSize: "12px" } as const;

const TOOLTIP_STYLE = {
  backgroundColor: "#fff",
  border: "1px solid #E5E7EB",
  borderRadius: "8px",
  boxShadow: "0 4px 12px rgba(0, 0, 0, 0.1)",
} as const;

const DOT_OXY = { fill: "#3FA9F5", r: 4 } as const;
const DOT_TEMP = { fill: "#F1C40F", r: 4 } as const;
const DOT_PH = { fill: "#2ECC71", r: 4 } as const;

function limitForRange(r: TimeRange) {
  if (r === "24h") return 288;
  if (r === "7d") return 1000;
  return 2000;
}

function formatTime(ts: string, range: TimeRange) {
  if (range === "24h") {
    return formatChartTime(ts);
  }
  return formatChartDate(ts);
}

export const TrendChart = memo(function TrendChart({ pondId }: TrendChartProps) {
  const [timeRange, setTimeRange] = useState<TimeRange>("24h");

  const [data, setData] = useState<TrendPoint[]>([]);
  const [loading, setLoading] = useState(false);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const onPickRange = useCallback((e: React.MouseEvent, id: TimeRange) => {
    e.preventDefault();
    e.stopPropagation();
    setTimeRange(id);
  }, []);

  useEffect(() => {
    let alive = true;

    async function load() {
      if (!pondId) {
        setData([]);
        setErrMsg(null);
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setErrMsg(null);

        const limit = limitForRange(timeRange);

        // ✅ conectado al backend: GET /history/{pondId}?limit=...
        const h = await getPondHistory(pondId, limit);

        if (!alive) return;

        const safe = Array.isArray(h) ? h : [];
        const sorted = [...safe].sort(
          (a: any, b: any) => dateToMillis(a.timestamp) - dateToMillis(b.timestamp)
        );

        const mapped: TrendPoint[] = sorted.map((m: any) => ({
          time: formatTime(String(m.timestamp), timeRange),
          oxygen: m.oxygen != null ? Number(m.oxygen) : undefined,
          temperature: m.temperature != null ? Number(m.temperature) : undefined,
          ph: m.ph != null ? Number(m.ph) : undefined,
        }));

        setData(mapped);
      } catch (e: any) {
        if (!alive) return;
        setData([]);
        setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando tendencias");
      } finally {
        if (!alive) return;
        setLoading(false);
      }
    }

    load();

    // ✅ “tiempo real”: refresca cada 5s (ajústalo si quieres)
    const t = pondId ? setInterval(load, 5000) : null;

    return () => {
      alive = false;
      if (t) clearInterval(t);
    };
  }, [pondId, timeRange]);

  const safeData = useMemo(() => (Array.isArray(data) ? data : []), [data]);

  return (
    <motion.div
      initial={false}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="rounded-xl border border-gray-200 bg-white p-4 shadow-lg md:p-6"
    >
      {/* Header */}
      <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h3 className="text-lg text-gray-900 flex items-center gap-2">
            <div className="w-1 h-6 bg-[#3FA9F5] rounded-full" />
            Tendencias en Tiempo Real
          </h3>
          <div className="text-xs text-gray-500 mt-1">
            {pondId ? `Estanque: ${pondId}` : "Selecciona un estanque"}
            {loading ? " · cargando…" : ""}
            {errMsg ? " · error" : ""}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {TIME_RANGES.map((range) => (
            <button
              key={range.id}
              type="button"
              onClick={(e) => onPickRange(e, range.id)}
              className={`min-h-10 rounded-lg px-3 py-2 text-sm transition-all sm:px-4 ${
                timeRange === range.id
                  ? "bg-[#3FA9F5] text-white shadow-md"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
              disabled={!pondId}
            >
              {range.label}
            </button>
          ))}
        </div>
      </div>

      {errMsg && (
        <div className="text-sm text-red-600 mb-4">
          ❌ {errMsg} {pondId ? `(pond: ${pondId})` : ""}
        </div>
      )}

      {/* Chart */}
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={safeData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
          <XAxis dataKey="time" stroke="#6B7280" style={AXIS_STYLE} />
          <YAxis stroke="#6B7280" style={AXIS_STYLE} />
          <Tooltip contentStyle={TOOLTIP_STYLE} />
          <Legend wrapperStyle={{ paddingTop: "20px" }} iconType="line" />

          <Line
            type="monotone"
            dataKey="oxygen"
            name="Oxígeno (mg/L)"
            stroke="#3FA9F5"
            strokeWidth={2.5}
            dot={DOT_OXY}
            activeDot={{ r: 6 }}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="temperature"
            name="Temperatura (°C)"
            stroke="#F1C40F"
            strokeWidth={2.5}
            dot={DOT_TEMP}
            activeDot={{ r: 6 }}
            isAnimationActive={false}
          />
          <Line
            type="monotone"
            dataKey="ph"
            name="pH"
            stroke="#2ECC71"
            strokeWidth={2.5}
            dot={DOT_PH}
            activeDot={{ r: 6 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </motion.div>
  );
});
