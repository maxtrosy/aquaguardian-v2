import { useEffect, useMemo, useState } from "react";
import { Check } from "lucide-react";

import { getAlerts, getPonds, resolveAlert, type AlertCause, type AlertOutcome, type AlertRow, type PondInfo } from "../../services/pondService";
import { getAuthUser } from "../../services/authService";
import { canResolveAlert } from "../../utils/permissions";
import { dateToMillis, formatDateTime, formatRelativeTime } from "../../utils/date";
import { ALERT_LEVELS, alertLevelOf, type AlertLevel } from "../../utils/states";
import { refreshWhileVisible } from "../../utils/polling";
import { Button, cx, Empty, Facts, Notice, Panel, Segmented, selectClass, Skeleton, Tag } from "./kit";

interface Alert {
  id: string; // clave local de React
  realId: string; // alert_id del backend, el que se usa en la API
  pondName: string;
  title: string;
  level: AlertLevel;
  timestamp: string;
  resolved: boolean;
  description: string;
  recommendations: string[];
  score: number | null;
  startedAt: string;
  resolvedAt: string | null;
  occurrences: number;
  outcome: AlertOutcome | null;
  causes: AlertCause[];
}

type Filter = "all" | "pending" | "resolved";

const FALLBACK_TITLE: Record<AlertLevel, string> = {
  critical: "Condición crítica",
  warning: "Lectura fuera de rango",
  info: "Evento registrado",
};

const FALLBACK_ACTION: Record<AlertLevel, string> = {
  critical: "Verificar aireación y recirculación, revisar los sensores y confirmar los valores con una medición manual.",
  warning: "Revisar la tendencia, verificar los equipos y validar la lectura del sensor.",
  info: "Registrar el evento y continuar el monitoreo.",
};

function toAlert(row: AlertRow, index: number, pondNames: Map<string, string>): Alert {
  const level = alertLevelOf(row.severity);
  const score = row.anomaly_score == null ? null : Number(row.anomaly_score);
  return {
    id: row.id ?? `${row.pond_id}-${row.timestamp}-${index}`,
    realId: row.id,
    pondName: pondNames.get(row.pond_id) || row.pond_id,
    title: row.title?.trim() || FALLBACK_TITLE[level],
    level,
    timestamp: row.timestamp,
    resolved: Boolean(row.resolved),
    description: row.message?.trim() || "Se detectó una condición anómala.",
    recommendations: row.recommendations?.length ? row.recommendations : [FALLBACK_ACTION[level]],
    score: score != null && Number.isFinite(score) ? score : null,
    startedAt: row.created_at,
    resolvedAt: row.resolved_at,
    occurrences: row.occurrences,
    outcome: row.outcome,
    causes: row.causes ?? [],
  };
}

function stateLabel(alert: Alert) {
  if (!alert.resolved) return "Pendiente";
  return alert.outcome === "false_alarm" ? "Falsa alarma" : "Resuelta";
}

function AlertDetail({
  alert,
  canResolve,
  resolving,
  onResolve,
}: {
  alert: Alert;
  canResolve: boolean;
  resolving: boolean;
  onResolve: (alert: Alert, outcome: AlertOutcome) => void;
}) {
  // El titulo ya dice lo mas grave: aqui solo va lo que quedaria escondido.
  const others = alert.causes.filter((cause) => !alert.title.toLowerCase().includes(cause.text.toLowerCase()));
  const byForecast = alert.causes.some((cause) => cause.source === "forecast");

  return (
    <div className="space-y-4">
      <p className="max-w-prose text-base">{alert.description}</p>
      <div>
        <h4 className="text-base">Qué hacer</h4>
        <ul className="mt-1 list-disc space-y-1 pl-5">
          {alert.recommendations.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
      </div>
      {others.length > 0 && (
        <div>
          <h4 className="text-base">{/^\d/.test(alert.title) ? "Qué se detectó" : "También se detectó"}</h4>
          <ul className="mt-1 list-disc space-y-1 pl-5">
            {others.map((cause) => (
              <li key={cause.text}>
                {cause.text}.{!alert.recommendations.includes(cause.advice) && ` ${cause.advice}`}
              </li>
            ))}
          </ul>
        </div>
      )}
      <Facts
        items={[
          { label: "Estanque", value: alert.pondName },
          { label: "Severidad", value: ALERT_LEVELS[alert.level].label },
          { label: "Empezó", value: formatDateTime(alert.startedAt) },
          ...(alert.occurrences > 1
            ? [
                { label: "Última lectura afectada", value: formatDateTime(alert.timestamp) },
                { label: "Lecturas afectadas", value: String(alert.occurrences) },
              ]
            : []),
          { label: "Estado", value: stateLabel(alert) },
          ...(alert.resolvedAt ? [{ label: "Se resolvió", value: formatDateTime(alert.resolvedAt) }] : []),
          ...(alert.score != null ? [{ label: "Puntaje de anomalía", value: alert.score.toFixed(2) }] : []),
        ]}
      />
      {!alert.resolved && canResolve && (
        <div className="space-y-2">
          <Button
            variant="primary"
            icon={Check}
            busy={resolving}
            onClick={() => onResolve(alert, "attended")}
            className="w-full"
          >
            {resolving ? "Guardando" : "Marcar como resuelta"}
          </Button>
          <Button disabled={resolving} onClick={() => onResolve(alert, "false_alarm")} className="w-full">
            Fue una falsa alarma
          </Button>
          <p className="text-sm text-soft">
            {byForecast
              ? "Si la marcas como falsa, el pronóstico avisará menos por esta causa en este estanque."
              : "Si se repite sin que haya un problema, ajusta el rango del estanque en Configuración."}
          </p>
        </div>
      )}
      {alert.resolved && canResolve && (
        <Button
          variant="quiet"
          busy={resolving}
          onClick={() => onResolve(alert, alert.outcome === "false_alarm" ? "attended" : "false_alarm")}
          className="-ml-4"
        >
          {alert.outcome === "false_alarm" ? "Sí era un problema" : "Fue una falsa alarma"}
        </Button>
      )}
    </div>
  );
}

// El prop `pondId` (estanque global del encabezado) se mantiene por compatibilidad pero
// NO se usa como filtro por defecto: esta pantalla muestra TODAS las alertas accesibles.
// El filtro por estanque es local y arranca en "Todos".
export function AlertsTab({ pondId: _ignoredGlobalPond }: { pondId?: string }) {
  const [filter, setFilter] = useState<Filter>("all");
  const [pondFilter, setPondFilter] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [rows, setRows] = useState<AlertRow[] | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [resolvingIds, setResolvingIds] = useState<Set<string>>(() => new Set());
  const [resolveError, setResolveError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    getPonds()
      .then((list) => {
        if (alive) setPonds(list);
      })
      .catch(() => {
        /* el selector queda solo con "Todos" */
      });
    return () => {
      alive = false;
    };
  }, [refreshKey]);

  useEffect(() => {
    let alive = true;

    async function load() {
      try {
        const list = await getAlerts({ pondId: pondFilter || undefined, limit: 200 });
        if (!alive) return;
        setRows(Array.isArray(list) ? list : []);
        setErrMsg(null);
      } catch (e: any) {
        if (!alive) return;
        setRows((prev) => prev ?? []);
        setErrMsg(e.message);
      }
    }

    load();
    const stop = refreshWhileVisible(load);

    return () => {
      alive = false;
      stop();
    };
  }, [pondFilter, refreshKey]);

  const alerts = useMemo(() => {
    const names = new Map(ponds.map((p) => [p.pond_id, p.name || p.pond_id]));
    return [...(rows ?? [])]
      .sort((a, b) => dateToMillis(b.timestamp) - dateToMillis(a.timestamp))
      .map((row, index) => toAlert(row, index, names));
  }, [rows, ponds]);

  const pending = alerts.filter((a) => !a.resolved).length;
  const visible = alerts.filter((a) => filter === "all" || (filter === "resolved") === a.resolved);
  const selected = visible.find((a) => a.id === selectedId) ?? null;
  // En escritorio hay sitio para el detalle: se muestra la mas reciente si no se eligio ninguna.
  const shown = selected ?? visible[0] ?? null;
  const canResolve = canResolveAlert(getAuthUser());

  const handleResolve = async (alert: Alert, outcome: AlertOutcome) => {
    if (resolvingIds.has(alert.id)) return;
    setResolveError(null);
    setResolvingIds((prev) => new Set(prev).add(alert.id));

    try {
      await resolveAlert(alert.realId, outcome);
      setRefreshKey((k) => k + 1);
    } catch (e: any) {
      setResolveError(e.message);
    } finally {
      setResolvingIds((prev) => {
        const next = new Set(prev);
        next.delete(alert.id);
        return next;
      });
    }
  };

  const select = (id: string) => {
    const wide = window.matchMedia("(min-width: 1024px)").matches;
    setSelectedId(!wide && selected?.id === id ? null : id);
  };

  const detailOf = (alert: Alert) => (
    <AlertDetail
      alert={alert}
      canResolve={canResolve}
      resolving={resolvingIds.has(alert.id)}
      onResolve={(a, outcome) => void handleResolve(a, outcome)}
    />
  );

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
      <div className="min-w-0 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Segmented
            label="Estado de la alerta"
            value={filter}
            onChange={setFilter}
            options={[
              { id: "all", label: `Todas (${alerts.length})` },
              { id: "pending", label: `Pendientes (${pending})` },
              { id: "resolved", label: `Resueltas (${alerts.length - pending})` },
            ]}
          />
          <select
            aria-label="Filtrar por estanque"
            value={pondFilter}
            onChange={(e) => setPondFilter(e.target.value)}
            className={cx(selectClass, "sm:w-auto")}
          >
            <option value="">Todos los estanques</option>
            {ponds.map((p) => (
              <option key={p.pond_id} value={p.pond_id}>
                {p.name || p.pond_id}
              </option>
            ))}
          </select>
        </div>

        {resolveError && (
          <Notice tone="error" onClose={() => setResolveError(null)}>
            No se pudo guardar el cambio. {resolveError}
          </Notice>
        )}
        {errMsg && <Notice tone="error">{errMsg}</Notice>}

        <Panel flush>
          {rows === null ? (
            <Skeleton label="Cargando la lista" rows={3} />
          ) : visible.length === 0 ? (
            <Empty
              title={filter === "resolved" ? "Aún no hay alertas resueltas" : "No hay alertas pendientes"}
              hint="Se crea una alerta cuando una lectura sale del rango configurado, es rara para el estanque o una sonda deja de medir."
            />
          ) : (
            <ul className="divide-y divide-line">
              {visible.map((alert) => {
                const isSelected = selected?.id === alert.id;
                return (
                  <li key={alert.id} className={cx(isSelected ? "bg-action-tint" : shown?.id === alert.id && "lg:bg-action-tint")}>
                    <button
                      type="button"
                      aria-expanded={isSelected}
                      onClick={() => select(alert.id)}
                      className={cx(
                        "grid w-full grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1.5 px-4 py-3.5 text-left transition-colors sm:grid-cols-[8.5rem_minmax(0,1fr)_auto] md:px-5",
                        !isSelected && "hover:bg-ground"
                      )}
                    >
                      <Tag tone={ALERT_LEVELS[alert.level].tone}>{ALERT_LEVELS[alert.level].label}</Tag>
                      <span className="col-span-2 row-start-2 min-w-0 sm:col-span-1 sm:col-start-2 sm:row-start-1">
                        <span className="block font-semibold text-ink">{alert.title}</span>
                        <span className="block text-sm text-soft">
                          {alert.pondName}, {formatRelativeTime(alert.timestamp).toLowerCase()}
                        </span>
                      </span>
                      <span className={cx("col-start-2 row-start-1 text-sm font-semibold sm:col-start-3", !alert.resolved ? "text-ink" : alert.outcome === "false_alarm" ? "text-soft" : "text-ok")}>
                        {stateLabel(alert)}
                      </span>
                    </button>
                    {isSelected && <div className="border-t border-line bg-panel px-4 py-4 lg:hidden">{detailOf(alert)}</div>}
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>
      </div>

      <aside className="hidden lg:sticky lg:top-20 lg:block">
        {shown && <Panel title={shown.title}>{detailOf(shown)}</Panel>}
      </aside>
    </div>
  );
}
