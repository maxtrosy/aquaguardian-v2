import { useEffect, useMemo, useState } from "react";
import { Download } from "lucide-react";

import { getPondSeries, type Series } from "../../services/pondService";
import { formatDateTime } from "../../utils/date";
import { PARAMS, usePondRanges } from "../../utils/params";
import { Button, Empty, Notice, Panel, Segmented, Skeleton } from "./kit";
import { SeriesChart, toSeries } from "./SeriesChart";
import { RANGE_HOURS, TIME_RANGES, type TimeRange } from "./TrendChart";

const CSV_COLUMNS = ["timestamp", "oxygen", "ph", "temperature", "turbidity", "ammonia", "nitrite"] as const;

export function TrendsTab({ pondId }: { pondId: string }) {
  const [timeRange, setTimeRange] = useState<TimeRange>("7d");
  const [series, setSeries] = useState<Series | null>(null);
  const [exporting, setExporting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const ranges = usePondRanges(pondId);

  useEffect(() => {
    let alive = true;

    async function load() {
      if (!pondId) {
        setSeries(null);
        setErrMsg(null);
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setErrMsg(null);
        const next = await getPondSeries(pondId, RANGE_HOURS[timeRange]);
        if (alive) setSeries(next);
      } catch (e: any) {
        if (!alive) return;
        setSeries(null);
        setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando historial");
      } finally {
        if (alive) setLoading(false);
      }
    }

    load();

    return () => {
      alive = false;
    };
  }, [pondId, timeRange]);

  const rows = series?.rows ?? [];

  const points = useMemo(() => toSeries(series?.rows ?? []), [series]);
  const measured = PARAMS.filter((param) => points.some((point) => point[param.key] != null));
  const missing = PARAMS.filter((param) => !measured.includes(param));

  const exportCsv = async () => {
    // La grafica muestra una parte de las lecturas; el archivo las lleva todas.
    let all = rows;
    try {
      setExporting(true);
      if (series && series.total > rows.length) all = (await getPondSeries(pondId, RANGE_HOURS[timeRange], 20000)).rows;
    } catch (e: any) {
      setErrMsg(e.message);
      return;
    } finally {
      setExporting(false);
    }
    const lines = all.map((row) => CSV_COLUMNS.map((column) => row[column] ?? "").join(","));
    const blob = new Blob([[CSV_COLUMNS.join(","), ...lines].join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `tendencias_${pondId}_${timeRange}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!pondId) {
    return (
      <Panel flush>
        <Empty title="No hay un estanque seleccionado" hint="Elige uno en la barra superior para ver sus tendencias. Si aún no tienes, créalo en Estanques." />
      </Panel>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Segmented label="Periodo" options={TIME_RANGES} value={timeRange} onChange={setTimeRange} />
        <Button icon={Download} onClick={() => void exportCsv()} busy={exporting} disabled={!rows.length}>
          Exportar CSV
        </Button>
      </div>

      {errMsg && <Notice tone="error">No se pudo cargar el historial de {pondId}. {errMsg}</Notice>}

      {loading ? (
        <Panel flush>
          <Skeleton label="Cargando tendencias" rows={6} />
        </Panel>
      ) : points.length < 2 ? (
        !errMsg && (
          <Panel flush>
            <Empty title="No hay suficientes lecturas en este periodo" hint="Prueba con un periodo más largo." />
          </Panel>
        )
      ) : (
        <Panel>
          <p className="mb-5 max-w-prose text-sm text-soft">
            {series!.total.toLocaleString("es-CO")} lecturas ({formatDateTime(rows[0].timestamp)} a{" "}
            {formatDateTime(rows[rows.length - 1].timestamp)}). La franja verde es el rango configurado y los puntos rojos son
            lecturas fuera de él.
            {series!.total > rows.length && " De cada tramo se dibujan la más baja y la más alta; el CSV las trae todas."}
            {missing.length > 0 && ` Sin lecturas en este periodo: ${missing.map((p) => p.name.toLowerCase()).join(" y ")}.`}
          </p>
          <div className="grid gap-x-8 gap-y-7 lg:grid-cols-2">
            {measured.map((param) => (
              <SeriesChart key={param.key} points={points} param={param} range={ranges[param.key]} height={190} />
            ))}
          </div>
        </Panel>
      )}
    </div>
  );
}
