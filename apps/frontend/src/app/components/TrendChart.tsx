import { memo, useEffect, useState } from "react";

import { getPondSeries } from "../../services/pondService";
import { PARAM_BY_KEY, type Ranges } from "../../utils/params";
import { refreshWhileVisible } from "../../utils/polling";
import { Empty, Notice, Panel, Segmented, Skeleton } from "./kit";
import { SeriesChart, toSeries, type SeriesPoint } from "./SeriesChart";

export type TimeRange = "24h" | "7d" | "30d";

export const TIME_RANGES: ReadonlyArray<{ id: TimeRange; label: string }> = [
  { id: "24h", label: "24 horas" },
  { id: "7d", label: "7 días" },
  { id: "30d", label: "30 días" },
];

export const RANGE_HOURS: Record<TimeRange, number> = { "24h": 24, "7d": 7 * 24, "30d": 30 * 24 };

const SERIES = [PARAM_BY_KEY.oxygen, PARAM_BY_KEY.temperature, PARAM_BY_KEY.ph];

export const TrendChart = memo(function TrendChart({ pondId, ranges }: { pondId: string; ranges: Ranges }) {
  const [timeRange, setTimeRange] = useState<TimeRange>("24h");
  const [data, setData] = useState<SeriesPoint[] | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    setData(null);

    async function load() {
      try {
        const series = await getPondSeries(pondId, RANGE_HOURS[timeRange], 500);
        if (!alive) return;
        setData(toSeries(series.rows));
        setErrMsg(null);
      } catch (e: any) {
        if (!alive) return;
        setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando tendencias");
      }
    }

    load();
    const stop = refreshWhileVisible(load);

    return () => {
      alive = false;
      stop();
    };
  }, [pondId, timeRange]);

  return (
    <Panel
      title="Evolución"
      aside={<Segmented label="Periodo" options={TIME_RANGES} value={timeRange} onChange={setTimeRange} />}
      flush
    >
      {errMsg && (
        <div className="px-4 pb-3 md:px-5">
          <Notice tone="error">No se pudo cargar la evolución. {errMsg}</Notice>
        </div>
      )}
      {data === null ? (
        !errMsg && <Skeleton label="Cargando evolución" />
      ) : data.length < 2 ? (
        <Empty title="No hay suficientes lecturas en este periodo" hint="Prueba con un periodo más largo." />
      ) : (
        <div className="space-y-4 px-4 pb-4 md:px-5">
          {SERIES.map((param, index) => (
            <SeriesChart
              key={param.key}
              points={data}
              param={param}
              range={ranges[param.key]}
              height={index === SERIES.length - 1 ? 145 : 125}
              showTime={index === SERIES.length - 1}
            />
          ))}
        </div>
      )}
    </Panel>
  );
});
