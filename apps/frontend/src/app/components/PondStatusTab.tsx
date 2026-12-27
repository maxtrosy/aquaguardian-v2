import { useEffect, useMemo, useState } from "react";

import { getPondHistory, getPondStatus, type HistoryRow, type StatusResponse } from "../../services/pondService";
import { dateToMillis, formatDateTime, formatRelativeTime } from "../../utils/date";
import { PARAMS, rangeText, readingState, usePondRanges, valueOf } from "../../utils/params";
import { engineLabel, labelOf, toneOf, type Tone } from "../../utils/states";
import { refreshWhileVisible } from "../../utils/polling";
import { cx, Empty, Facts, Notice, Panel, Skeleton, Tag } from "./kit";
import { Readings } from "./Readings";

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


const BAR: Record<Tone, string> = { ok: "bg-ok", warn: "bg-warn-band", crit: "bg-crit", off: "bg-edge" };

type Index = { label: string; hint: string; value: number; tone: Tone; word: string };

function IndexRow({ item }: { item: Index }) {
  return (
    <li className="px-4 py-3 md:px-5">
      <div className="flex items-baseline justify-between gap-3">
        <span className="font-semibold text-ink">{item.label}</span>
        <span className="whitespace-nowrap text-lg font-bold text-ink">
          {item.value}% <span className="text-sm font-normal text-soft">{item.word}</span>
        </span>
      </div>
      <div className="mt-1.5 h-2 overflow-hidden rounded-[2px] bg-side" aria-hidden="true">
        <div className={cx("h-full", BAR[item.tone])} style={{ width: `${item.value}%` }} />
      </div>
      <p className="mt-1.5 text-sm text-soft">{item.hint}</p>
    </li>
  );
}

export function PondStatusTab({ pondId }: { pondId: string }) {
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [history, setHistory] = useState<HistoryRow[]>([]);
  const ranges = usePondRanges(pondId);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!pondId) return;

    let alive = true;

    async function load(initial = false) {
      try {
        if (initial) setLoading(true);
        const s = await getPondStatus(pondId);
        if (!alive) return;
        setStatus(s);
        setErr(null);

        const h = await getPondHistory(pondId, 50);
        if (!alive) return;
        setHistory(
          (Array.isArray(h) ? h : []).sort((a, b) => dateToMillis(a.timestamp) - dateToMillis(b.timestamp))
        );
      } catch (e: any) {
        if (!alive) return;
        setErr(e?.response?.data?.detail || e?.message || "No se pudo consultar el servidor.");
        setStatus(null);
        setHistory([]);
      } finally {
        if (!alive) return;
        if (initial) setLoading(false);
      }
    }

    load(true);
    const stop = refreshWhileVisible(() => load(false));

    return () => {
      alive = false;
      stop();
    };
  }, [pondId]);

  const latest = status;

  const indexes = useMemo<Index[]>(() => {
    if (!latest) return [];

    // Agua: promedio pH + turbidez + oxígeno
    const sOxy = latest.oxygen == null ? null : scoreInRange(latest.oxygen, [5.0, 8.5], 0.8);
    const waterScores = [
      latest.ph == null ? null : scoreInRange(latest.ph, [6.5, 7.5]),
      latest.turbidity == null ? null : scoreInRange(latest.turbidity, [0, 35], 10),
      sOxy,
    ].filter((score): score is number => score != null);
    const waterHealth = waterScores.length
      ? Math.round(waterScores.reduce((sum, score) => sum + score, 0) / waterScores.length)
      : null;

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
    let thermalStability: number | null = null;
    const temps = history.map((x) => x.temperature).filter((n): n is number => n != null);
    if (temps.length >= 5) {
      const maxT = Math.max(...temps);
      const minT = Math.min(...temps);
      const range = maxT - minT; // °C
      thermalStability = Math.round(clamp(100 - range * 18, 0, 100));
    }

    // Calidad oxígeno: directo
    const oxygenQuality = sOxy == null ? null : Math.round(sOxy);

    // En riesgo, un valor alto es malo; en los demas, un valor alto es bueno.
    const good = (value: number) =>
      value >= 75
        ? { tone: "ok" as const, word: "buena" }
        : value >= 50
          ? { tone: "warn" as const, word: "regular" }
          : { tone: "crit" as const, word: "baja" };
    const risk = { tone: toneOf(latest.risk_level), word: labelOf(latest.risk_level).toLowerCase() };

    const items = [
      { label: "Nivel de riesgo", hint: "Puntaje del análisis de la última lectura.", value: riskPercent, ...risk },
      { label: "Salud general del agua", hint: "Promedio de lo que se midió de pH, turbidez y oxígeno.", value: waterHealth, ...good(waterHealth ?? 0) },
      { label: "Calidad del oxígeno", hint: "Qué tan cerca está de 5 a 8.5 mg/L.", value: oxygenQuality, ...good(oxygenQuality ?? 0) },
      {
        label: "Estabilidad térmica",
        hint: `Variación de temperatura en las últimas ${temps.length} lecturas.`,
        value: thermalStability,
        ...good(thermalStability ?? 0),
      },
    ];
    // Sin el dato no hay indice: un cero diria que el agua esta mal.
    return items.filter((item): item is Index => item.value != null);
  }, [latest, history]);

  if (!pondId) {
    return (
      <Panel flush>
        <Empty title="No hay un estanque seleccionado" hint="Elige uno en la barra superior para ver su estado. Si aún no tienes, créalo en Estanques." />
      </Panel>
    );
  }
  if (loading) {
    return (
      <Panel flush>
        <Skeleton label={`Cargando el estado de ${pondId}`} rows={6} />
      </Panel>
    );
  }
  if (err) return <Notice tone="error">No se pudo cargar el estado de {pondId}. {err}</Notice>;
  if (!latest) {
    return (
      <Panel flush>
        <Empty title={`${pondId} todavía no tiene mediciones`} hint="Cuando llegue la primera lectura aparecerá aquí." />
      </Panel>
    );
  }

  const outOfRange = PARAMS.map((param) => ({
    param,
    state: readingState(param.key, valueOf(latest, param.key), ranges[param.key]),
  })).filter(({ state }) => state.tone === "warn" || state.tone === "crit");
  const reported = PARAMS.filter((param) => Number.isFinite(valueOf(latest, param.key))).length;
  const reason = (latest.alert_reason || "").trim();
  const recommendations = Array.isArray(latest.recommendations) ? latest.recommendations : [];

  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_22rem] xl:items-start">
      <div className="min-w-0 space-y-5">
        <Panel
          title="Diagnóstico"
          aside={<Tag tone={toneOf(latest.system_state)}>{labelOf(latest.system_state)}</Tag>}
        >
          <p className="max-w-prose text-lg text-ink">{reason ? `${reason}.` : "El análisis no incluyó una explicación."}</p>
          {outOfRange.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-5">
              {outOfRange.map(({ param, state }) => (
                <li key={param.key}>
                  {param.name}: {state.label.toLowerCase()}, el rango es {rangeText(ranges[param.key], param.unit)}.
                </li>
              ))}
            </ul>
          )}
          {recommendations.length > 0 && (
            <>
              <h4 className="mt-5 text-base">Qué hacer</h4>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {recommendations.map((text) => (
                  <li key={text}>{text}</li>
                ))}
              </ul>
            </>
          )}
        </Panel>

        <Panel title="Parámetros" flush>
          <Readings rows={history.length ? history : [latest]} ranges={ranges} all />
        </Panel>
      </div>

      <div className="min-w-0 space-y-5">
        <Panel title="Índices" flush>
          <ul className="divide-y divide-line border-t border-line">
            {indexes.map((item) => (
              <IndexRow key={item.label} item={item} />
            ))}
          </ul>
        </Panel>
        <Panel title="Origen de los datos">
          <Facts
            items={[
              { label: "Parámetros recibidos", value: `${reported} de ${PARAMS.length}` },
              { label: "Última medición", value: formatRelativeTime(latest.timestamp) },
              { label: "Fecha", value: formatDateTime(latest.timestamp) },
              { label: "Nivel de alerta", value: labelOf(latest.alert_level) },
              { label: "Motor de análisis", value: engineLabel(latest.model_version) },
            ]}
          />
        </Panel>
      </div>
    </div>
  );
}
