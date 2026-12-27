import { lazy, Suspense, useEffect, useRef, useState } from "react";

import {
  getPondHistory,
  getPondStatus,
  type HistoryRow,
  type StatusResponse,
} from "../../services/pondService";
import { dateToMillis, formatDateTime, formatRelativeTime } from "../../utils/date";
import { usePondRanges } from "../../utils/params";
import { engineLabel, labelOf, toneOf, type Tone } from "../../utils/states";
import { refreshWhileVisible } from "../../utils/polling";
import { cx, Empty, Facts, Notice, Panel, Skeleton } from "./kit";
import { Readings } from "./Readings";
import { Scale } from "./Scale";

// Primero sale como esta el agua; la grafica llega despues.
const TrendChart = lazy(() => import("./TrendChart").then((m) => ({ default: m.TrendChart })));

function safeNum(v: unknown, fallback = 0) {
  const n = typeof v === "number" ? v : Number(v);
  return Number.isFinite(n) ? n : fallback;
}

const VERDICT: Record<Tone, { band: string; text: string }> = {
  ok: { band: "bg-ok-band text-white", text: "está en rango" },
  warn: { band: "bg-warn-band text-ink", text: "requiere atención" },
  crit: { band: "bg-crit text-white", text: "está en estado crítico" },
  off: { band: "bg-soft text-white", text: "no tiene un estado reciente" },
};

/** El foco de la pantalla: como esta el agua y que hacer. El color de la franja es el estado. */
function Verdict({ status }: { status: StatusResponse }) {
  const tone = toneOf(status.system_state);
  const verdict = VERDICT[tone];
  const recommendations = Array.isArray(status.recommendations) ? status.recommendations : [];

  return (
    <section
      className={cx("grid gap-x-10 gap-y-5 rounded-panel p-5 md:grid-cols-[5fr_4fr] md:p-6", verdict.band)}
    >
      <div>
        <h3 aria-live="polite" className="text-2xl md:text-3xl">
          {status.name || status.pond_id} {verdict.text}
        </h3>
        {status.alert_reason?.trim() && <p className="mt-2 max-w-prose text-base">{status.alert_reason.trim()}.</p>}
        <p className="mt-4 text-sm" title={formatDateTime(status.timestamp)}>
          Última medición: {formatRelativeTime(status.timestamp).toLowerCase()}, {formatDateTime(status.timestamp)}
        </p>
      </div>
      {recommendations.length > 0 && (
        <div>
          <h4 className="text-base">Qué hacer</h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-base">
            {recommendations.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

function RiskPanel({ status }: { status: StatusResponse }) {
  const score = safeNum(status.anomaly_score);
  const threshold = safeNum(status.threshold);
  const tone: Tone = !status.is_anomaly ? "ok" : toneOf(status.risk_level) === "crit" ? "crit" : "warn";

  return (
    <Panel title="Análisis de riesgo" hint="Qué tan lejos de lo normal está la última lectura">
      <p className="text-2xl font-bold text-ink">
        {score.toFixed(2)} <span className="text-base font-normal text-soft">de 1</span>
      </p>
      <Scale
        value={score}
        domain={[0, Math.max(1, threshold * 1.5)]}
        low={null}
        high={threshold > 0 ? threshold : null}
        tone={tone}
        label={`Puntaje ${score.toFixed(2)} de 1, riesgo medio desde ${threshold.toFixed(2)}`}
      />
      <div className="mt-2">
        <Facts
          items={[
            { label: "Nivel de riesgo", value: labelOf(status.risk_level) },
            ...(threshold > 0 ? [{ label: "Pasa a medio desde", value: threshold.toFixed(2) }] : []),
            { label: "Motor de análisis", value: engineLabel(status.model_version) },
          ]}
        />
      </div>
    </Panel>
  );
}

// recibe pondId desde el padre
export function DashboardTab({ pondId }: { pondId: string }) {
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [history, setHistory] = useState<HistoryRow[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const ranges = usePondRanges(pondId);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  // evita re-renders tontos / peticiones repetidas si timestamp no cambia
  const lastStatusTsRef = useRef<string | null>(null);
  const reqSeqRef = useRef(0); // para ignorar respuestas tardías
  const selectedPondRef = useRef<string>("");

  useEffect(() => {
    if (!pondId) return;

    let alive = true;
    const mySeq = ++reqSeqRef.current;
    selectedPondRef.current = pondId;

    async function load(initial = false) {
      try {
        if (initial) setLoading(true);

        const s = await getPondStatus(pondId);

        // si ya no aplica (pond cambió o hubo otra request), ignora
        if (!alive || mySeq !== reqSeqRef.current || selectedPondRef.current !== pondId) return;

        const statusChanged = lastStatusTsRef.current !== s.timestamp;
        lastStatusTsRef.current = s.timestamp;

        setStatus(s);
        setErrMsg(null);

        // solo baja history si:
        // - es carga inicial
        // - o llegó un status nuevo (timestamp cambió)
        if (initial || statusChanged) {
          const h = await getPondHistory(pondId, 200);

          if (!alive || mySeq !== reqSeqRef.current || selectedPondRef.current !== pondId) return;

          const next = Array.isArray(h) ? h : [];

          // asegura orden por timestamp asc
          next.sort(
            (a, b) => dateToMillis(a.timestamp) - dateToMillis(b.timestamp)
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
          "No se pudo consultar el servidor.";
        setErrMsg(msg);
      } finally {
        if (!alive || mySeq !== reqSeqRef.current) return;
        setLoading(false);
      }
    }

    // reset al cambiar pondId
    lastStatusTsRef.current = null;
    setStatus(null);
    setHistory([]);
    setErrMsg(null);
    setLoading(true);

    load(true);
    const stop = refreshWhileVisible(() => load(false));

    return () => {
      alive = false;
      stop();
    };
  }, [pondId]);

  if (!pondId) {
    return (
      <Panel flush>
        <Empty title="No hay un estanque seleccionado" hint="Elige uno en la barra superior para ver sus lecturas. Si aún no tienes, créalo en Estanques." />
      </Panel>
    );
  }

  if (loading) {
    return (
      <Panel flush>
        <Skeleton label={`Cargando lecturas de ${pondId}`} rows={6} />
      </Panel>
    );
  }

  if (errMsg && !status) return <Notice tone="error">No se pudieron cargar las lecturas de {pondId}. {errMsg}</Notice>;

  if (!status || !history.length) {
    return (
      <Panel flush>
        <Empty
          title={`${status?.name || pondId} todavía no tiene mediciones`}
          hint="Cuando un dispositivo envíe la primera lectura aparecerá aquí."
        />
      </Panel>
    );
  }

  return (
    <div className="space-y-5">
      {errMsg && <Notice tone="error">No se pudo actualizar. Se muestran las últimas lecturas recibidas. {errMsg}</Notice>}
      <Verdict status={status} />
      <Panel title="Lecturas" flush>
        <Readings rows={history} ranges={ranges} />
      </Panel>
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_21rem] lg:items-start">
        <Suspense
          fallback={
            <Panel title="Evolución" flush>
              <Skeleton label="Cargando evolución" rows={6} />
            </Panel>
          }
        >
          <TrendChart pondId={pondId} ranges={ranges} />
        </Suspense>
        <RiskPanel status={status} />
      </div>
    </div>
  );
}
