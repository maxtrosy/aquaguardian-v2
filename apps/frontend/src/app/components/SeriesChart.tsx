import { memo, useMemo } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { SeriesRow } from "../../services/pondService";
import { dateToMillis, formatAxisTime, formatDateTime } from "../../utils/date";
import { formatValue, rangeText, readingState, type Param, type Range } from "../../utils/params";

export type SeriesPoint = { t: number } & Record<string, number | null>;

export function toSeries(rows: SeriesRow[]): SeriesPoint[] {
  const num = (v: unknown) => (v == null || !Number.isFinite(Number(v)) ? null : Number(v));
  return rows
    .map((row) => ({
      t: dateToMillis(row.timestamp),
      oxygen: num(row.oxygen),
      ph: num(row.ph),
      temperature: num(row.temperature),
      turbidity: num(row.turbidity),
      ammonia: num(row.ammonia),
      nitrite: num(row.nitrite),
    }))
    .filter((point) => Number.isFinite(point.t))
    .sort((a, b) => a.t - b.t);
}

const TICK = { fontSize: 13, fill: "var(--color-soft)" } as const;

/** Un parametro por grafica, con su propia escala y su rango configurado de fondo. */
export const SeriesChart = memo(function SeriesChart({
  points,
  param,
  range,
  height = 150,
  showTime = true,
}: {
  points: SeriesPoint[];
  param: Param;
  range: Range;
  height?: number;
  showTime?: boolean;
}) {
  const { yDomain, xTicks, span, last } = useMemo(() => {
    const values = points.map((p) => p[param.key]).filter((v): v is number => v != null);
    const lo = Math.min(...values, range.low ?? Number.POSITIVE_INFINITY);
    const hi = Math.max(...values, range.high ?? Number.NEGATIVE_INFINITY);
    const pad = (hi - lo || 1) * 0.12;
    const start = points[0]?.t ?? 0;
    const end = points[points.length - 1]?.t ?? 0;
    return {
      yDomain: [Math.max(0, lo - pad), hi + pad] as [number, number],
      xTicks: [0, 1, 2, 3, 4].map((i) => start + ((end - start) * i) / 4),
      span: end - start,
      last: values[values.length - 1] ?? Number.NaN,
    };
  }, [points, param.key, range.low, range.high]);

  const yTicks = [yDomain[0], (yDomain[0] + yDomain[1]) / 2, yDomain[1]];

  return (
    <figure className="min-w-0">
      <figcaption className="flex flex-wrap items-baseline justify-between gap-x-4">
        <span className="font-semibold text-ink">
          {param.name}{" "}
          <span className="font-normal text-soft">
            {formatValue(param, last)} {param.unit}
          </span>
        </span>
        <span className="text-sm text-soft">Rango: {rangeText(range, param.unit)}</span>
      </figcaption>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={points} syncId="lecturas" margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--color-line)" />
          <ReferenceArea
            y1={range.low ?? yDomain[0]}
            y2={range.high ?? yDomain[1]}
            fill="var(--color-ok-tint)"
            fillOpacity={0.75}
            ifOverflow="hidden"
          />
          <XAxis
            dataKey="t"
            type="number"
            domain={["dataMin", "dataMax"]}
            ticks={xTicks}
            tickFormatter={(t: number) => formatAxisTime(t, span)}
            tick={showTime ? TICK : false}
            height={showTime ? 26 : 6}
            stroke="var(--color-edge)"
            tickLine={false}
          />
          <YAxis
            domain={yDomain}
            ticks={yTicks}
            tickFormatter={(v: number) => v.toFixed(yDomain[1] < 2 ? 2 : 1)}
            tick={TICK}
            width={44}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            isAnimationActive={false}
            cursor={{ stroke: "var(--color-ink)", strokeWidth: 1 }}
            content={({ active, payload }) => {
              const point = payload?.[0]?.payload as SeriesPoint | undefined;
              const value = point?.[param.key];
              if (!active || !point || value == null) return null;
              const state = readingState(param.key, value, range);
              return (
                <div className="rounded-control bg-ink px-3 py-2 text-sm text-white">
                  <p className="font-semibold">
                    {formatValue(param, value)} {param.unit}
                    {state.tone !== "ok" && `, ${state.label.toLowerCase()}`}
                  </p>
                  <p>{formatDateTime(point.t)}</p>
                </div>
              );
            }}
          />
          <Line
            type="linear"
            dataKey={param.key}
            connectNulls
            stroke="var(--color-action)"
            strokeWidth={2}
            isAnimationActive={false}
            activeDot={{ r: 4, fill: "var(--color-action)", stroke: "var(--color-panel)", strokeWidth: 2 }}
            dot={({ key, cx, cy, payload }: any) => {
              const value = payload?.[param.key];
              const out = value != null && readingState(param.key, value, range).tone !== "ok";
              // Solo se marcan las lecturas fuera de rango.
              return out && Number.isFinite(cy) ? (
                <circle key={key} cx={cx} cy={cy} r={3.5} fill="var(--color-crit)" stroke="var(--color-panel)" strokeWidth={1} />
              ) : (
                <g key={key} />
              );
            }}
          />
        </LineChart>
      </ResponsiveContainer>
    </figure>
  );
});
