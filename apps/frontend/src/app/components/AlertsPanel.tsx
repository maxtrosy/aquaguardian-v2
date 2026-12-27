import { useEffect, useMemo, useState } from "react";
import { EyeOff } from "lucide-react";

import { getPondAlerts, type AlertRow } from "../../services/pondService";
import { formatDateTime } from "../../utils/date";
import { ALERT_LEVELS, alertLevelOf, type AlertLevel } from "../../utils/states";
import { refreshWhileVisible } from "../../utils/polling";
import { Button, cx, Empty, IconButton, Notice, Segmented, Sheet, Skeleton, Tag } from "./kit";

interface AlertsPanelProps {
  isOpen: boolean;
  onClose: () => void;
  pondId: string;
}

type Filter = "all" | AlertLevel;

const FILTER_LABELS: Record<AlertLevel, string> = {
  critical: "Críticas",
  warning: "Advertencias",
  info: "Informativas",
};

export function AlertsPanel({ isOpen, onClose, pondId }: AlertsPanelProps) {
  const [filter, setFilter] = useState<Filter>("all");
  const [rows, setRows] = useState<AlertRow[] | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  // Leidas y ocultas viven solo en esta sesion: la API no tiene un endpoint para guardarlas.
  const [readIds, setReadIds] = useState<Set<string>>(() => new Set());
  const [hiddenIds, setHiddenIds] = useState<Set<string>>(() => new Set());

  useEffect(() => {
    if (!isOpen) return;
    let alive = true;

    async function load() {
      if (!pondId) {
        setRows([]);
        return;
      }
      try {
        const list = await getPondAlerts(pondId, 200);
        if (!alive) return;
        setRows(Array.isArray(list) ? list : []);
        setErrMsg(null);
      } catch (e: any) {
        if (!alive) return;
        setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando alertas");
      }
    }

    setRows(null);
    setErrMsg(null);
    load();
    const stop = refreshWhileVisible(load);

    return () => {
      alive = false;
      stop();
    };
  }, [isOpen, pondId]);

  const alerts = useMemo(
    () =>
      (rows ?? [])
        .filter((row) => !hiddenIds.has(row.id))
        .map((row) => ({ ...row, level: alertLevelOf(row.severity), read: readIds.has(row.id) })),
    [rows, readIds, hiddenIds]
  );

  const levels = (Object.keys(FILTER_LABELS) as AlertLevel[]).filter((level) => alerts.some((a) => a.level === level));
  const visible = filter === "all" ? alerts : alerts.filter((a) => a.level === filter);
  const unread = alerts.filter((a) => !a.read).length;

  return (
    <Sheet open={isOpen} onClose={onClose} label="Alertas del estanque" title="Alertas del estanque">
      <div className="space-y-3 px-4 py-4 md:px-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-soft">{unread === 1 ? "1 sin leer" : `${unread} sin leer`}</p>
          <Button
            variant="quiet"
            disabled={!unread}
            onClick={() => setReadIds((prev) => new Set([...prev, ...alerts.map((a) => a.id)]))}
          >
            Marcar todo como leído
          </Button>
        </div>
        {levels.length > 1 && (
          <Segmented<Filter>
            label="Filtrar por severidad"
            value={filter}
            onChange={setFilter}
            options={[
              { id: "all", label: `Todas (${alerts.length})` },
              ...levels.map((level) => ({
                id: level,
                label: `${FILTER_LABELS[level]} (${alerts.filter((a) => a.level === level).length})`,
              })),
            ]}
          />
        )}
        {errMsg && <Notice tone="error">No se pudieron cargar las alertas. {errMsg}</Notice>}
      </div>

      {rows === null ? (
        !errMsg && <Skeleton label="Cargando alertas" rows={3} />
      ) : visible.length === 0 ? (
        <Empty
          title={pondId ? "Este estanque no tiene alertas" : "No hay un estanque seleccionado"}
          hint={pondId ? "Se crea una alerta cuando una lectura sale del rango configurado, es rara para el estanque o una sonda deja de medir." : "Elige uno en la barra superior."}
        />
      ) : (
        <ul className="divide-y divide-line border-t border-line">
          {visible.map((alert) => (
            <li key={alert.id} className={cx("px-4 py-4 md:px-5", !alert.read && "bg-ground")}>
              <div className="flex items-start justify-between gap-3">
                <Tag tone={ALERT_LEVELS[alert.level].tone}>{ALERT_LEVELS[alert.level].label}</Tag>
                <span className="text-sm font-semibold text-soft">{!alert.resolved ? "Pendiente" : alert.outcome === "false_alarm" ? "Falsa alarma" : "Resuelta"}</span>
              </div>
              <h3 className={cx("mt-2 text-base", alert.read && "font-semibold")}>
                {alert.title?.trim() || "Lectura fuera de rango"}
              </h3>
              <p className="mt-0.5 text-sm text-ink">{alert.message}</p>
              <div className="mt-1 flex min-h-11 items-center justify-between gap-2">
                <span className="text-sm text-soft">{formatDateTime(alert.timestamp)}</span>
                <span className="flex items-center">
                  {!alert.read && (
                    <Button
                      variant="quiet"
                      className="px-2.5"
                      onClick={() => setReadIds((prev) => new Set(prev).add(alert.id))}
                    >
                      Marcar leída
                    </Button>
                  )}
                  <IconButton
                    label="Ocultar de esta lista"
                    icon={EyeOff}
                    onClick={() => setHiddenIds((prev) => new Set(prev).add(alert.id))}
                  />
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Sheet>
  );
}
