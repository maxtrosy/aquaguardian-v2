import { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import { TriangleAlert, CheckCircle, Clock, X } from "lucide-react";

import { getAlerts, getPonds, resolveAlert, type AlertRow, type PondInfo } from "../../services/pondService";
import { getAuthUser } from "../../services/authService";
import { canResolveAlert } from "../../utils/permissions";
import { dateToMillis, formatDateTime } from "../../utils/date";

interface Alert {
  id: string;        // local compound ID used as React key
  realId: string;    // real backend alert_id used for API calls
  pondId: string;
  pondName: string;
  type: string;
  severity: "critical" | "warning" | "info";
  timestamp: string;
  status: "pending" | "resolved";
  description: string;
  recommendation: string;
}

type Filter = "all" | "pending" | "resolved";

function mapSeverity(severityRaw: string): Alert["severity"] {
  const s = (severityRaw || "").toLowerCase();
  if (s.includes("critical") || s.includes("crit") || s.includes("high") || s.includes("severe")) return "critical";
  if (s.includes("info") || s.includes("low") || s.includes("ok") || s.includes("normal")) return "info";
  return "warning";
}

function buildType(severityRaw: string) {
  return `Evento (${severityRaw || "warning"})`;
}

function buildDescription(row: AlertRow) {
  const score =
    row.anomaly_score === undefined || row.anomaly_score === null ? null : Number(row.anomaly_score);

  return score != null
    ? `Se detectó una condición anómala. Puntaje de anomalía: ${score.toFixed(3)}.`
    : `Se detectó una condición anómala.`;
}

function buildRecommendation(severity: Alert["severity"]) {
  if (severity === "critical")
    return "Acción inmediata: verificar aireación/recirculación, revisar sensores y confirmar valores con medición manual si es posible.";
  if (severity === "warning")
    return "Monitorear de cerca: revisar tendencia, verificar equipos y validar lectura del sensor.";
  return "Solo informativo: registrar el evento y continuar monitoreo.";
}

function makeId(row: AlertRow, idx: number) {
  return `${row.pond_id}-${row.timestamp}-${row.severity}-${row.anomaly_score ?? "na"}-${idx}`;
}

// El prop `pondId` (pond global del Header) se mantiene por compatibilidad pero
// NO se usa como filtro por defecto: la pantalla de Alertas muestra TODAS las
// alertas accesibles. El filtro por estanque es local y arranca en "Todos".
export function AlertsTab({ pondId: _ignoredGlobalPond }: { pondId?: string }) {
  const [filter, setFilter] = useState<Filter>("all");
  const [pondFilter, setPondFilter] = useState<string>(""); // "" = todos los estanques
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);

  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(false);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const [refreshKey, setRefreshKey] = useState(0);
  const [resolvingIds, setResolvingIds] = useState<Set<string>>(() => new Set());
  const [resolveError, setResolveError] = useState<string | null>(null);

  // Mapa pond_id -> nombre, para mostrar el estanque en cada alerta.
  const pondNames = useMemo(() => {
    const map = new Map<string, string>();
    for (const p of ponds) map.set(p.pond_id, p.name || p.pond_id);
    return map;
  }, [ponds]);

  // Cargar estanques accesibles (para el selector y los nombres).
  useEffect(() => {
    let alive = true;
    getPonds()
      .then((rows) => {
        if (alive) setPonds(rows);
      })
      .catch(() => {
        /* el selector simplemente queda con "Todos" */
      });
    return () => {
      alive = false;
    };
  }, [refreshKey]);

  useEffect(() => {
    let alive = true;

    async function load() {
      try {
        setLoading(true);
        setErrMsg(null);

        // ✅ backend: GET /alerts (todas las accesibles) o /alerts?pond_id=...
        const rows = await getAlerts({ pondId: pondFilter || undefined, limit: 200 });
        if (!alive) return;

        const safe = Array.isArray(rows) ? rows : [];

        // ordenar por timestamp desc (más recientes arriba)
        const sorted = [...safe].sort(
          (a, b) => dateToMillis(b.timestamp) - dateToMillis(a.timestamp)
        );

        const mapped: Alert[] = sorted.map((row, idx) => {
          const id = makeId(row, idx);
          const severity = mapSeverity(row.severity);
          const status: Alert["status"] = row.resolved ? "resolved" : "pending";

          return {
            id,
            realId: row.id ?? id,
            pondId: row.pond_id,
            pondName: pondNames.get(row.pond_id) || row.pond_id,
            type: buildType(row.severity),
            severity,
            timestamp: formatDateTime(row.timestamp),
            status,
            description: buildDescription(row),
            recommendation: buildRecommendation(severity),
          };
        });

        setAlerts(mapped);
        setSelectedAlert((prev) => (prev && mapped.some((a) => a.id === prev.id) ? prev : null));
      } catch (e: any) {
        if (!alive) return;
        const status = e?.response?.status;
        setAlerts([]);
        setSelectedAlert(null);
        if (status === 401) {
          setErrMsg("Tu sesión expiró. Inicia sesión nuevamente.");
        } else if (status === 403) {
          setErrMsg("No tienes permisos para ver estas alertas.");
        } else {
          setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando alertas");
        }
      } finally {
        if (!alive) return;
        setLoading(false);
      }
    }

    load();
    const t = setInterval(load, 5000);

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [pondFilter, refreshKey, pondNames]);

  const severityColors = {
    critical: {
      bg: "bg-[#E74C3C]/10",
      border: "border-[#E74C3C]",
      text: "text-[#E74C3C]",
      badge: "bg-[#E74C3C]",
      ring: "ring-[#E74C3C]/20",
    },
    warning: {
      bg: "bg-[#F1C40F]/10",
      border: "border-[#F1C40F]",
      text: "text-[#F1C40F]",
      badge: "bg-[#F1C40F]",
      ring: "ring-[#F1C40F]/20",
    },
    info: {
      bg: "bg-[#3FA9F5]/10",
      border: "border-[#3FA9F5]",
      text: "text-[#3FA9F5]",
      badge: "bg-[#3FA9F5]",
      ring: "ring-[#3FA9F5]/20",
    },
  };

  const counts = useMemo(() => {
    const pending = alerts.filter((a) => a.status === "pending").length;
    const resolved = alerts.filter((a) => a.status === "resolved").length;
    return { all: alerts.length, pending, resolved };
  }, [alerts]);

  const filteredAlerts = useMemo(() => {
    if (filter === "all") return alerts;
    return alerts.filter((a) => a.status === filter);
  }, [alerts, filter]);

  const handleResolve = async (alert: Alert) => {
    if (resolvingIds.has(alert.id)) return;          // already in flight
    setResolveError(null);
    setResolvingIds((prev) => new Set(prev).add(alert.id));

    try {
      await resolveAlert(alert.realId);
      // Success: refresh list from backend
      setRefreshKey((k) => k + 1);
      setSelectedAlert((prev) => (prev && prev.id === alert.id ? { ...prev, status: "resolved" } : prev));
    } catch (e: any) {
      const status = e?.response?.status;
      if (status === 403) {
        // 403 is dispatched globally by api.ts — no additional action needed here
      } else {
        const detail = e?.response?.data?.detail ?? e?.message ?? "No se pudo resolver la alerta.";
        setResolveError(detail);
      }
    } finally {
      setResolvingIds((prev) => {
        const next = new Set(prev);
        next.delete(alert.id);
        return next;
      });
    }
  };

  const currentUser = getAuthUser();

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Alerts Table */}
      <div className="lg:col-span-2 space-y-4">
        {/* Filters */}
        <div className="flex flex-col gap-2 rounded-xl border border-gray-200 bg-white p-4 shadow-sm sm:flex-row sm:flex-wrap sm:items-center">
          <button
            onClick={() => setFilter("all")}
            className={`min-h-10 rounded-lg px-4 py-2 text-sm transition-all ${
              filter === "all" ? "bg-[#3FA9F5] text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            Todas ({counts.all})
          </button>
          <button
            onClick={() => setFilter("pending")}
            className={`min-h-10 rounded-lg px-4 py-2 text-sm transition-all ${
              filter === "pending" ? "bg-[#3FA9F5] text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            Pendientes ({counts.pending})
          </button>
          <button
            onClick={() => setFilter("resolved")}
            className={`min-h-10 rounded-lg px-4 py-2 text-sm transition-all ${
              filter === "resolved" ? "bg-[#3FA9F5] text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            Resueltas ({counts.resolved})
          </button>

          {/* Filtro por estanque — por defecto "Todos los estanques" */}
          <select
            aria-label="Filtrar por estanque"
            value={pondFilter}
            onChange={(e) => setPondFilter(e.target.value)}
            className="w-full rounded-lg border border-gray-200 bg-gray-100 px-3 py-2 text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-[#3FA9F5]/30 sm:ml-auto sm:w-auto"
          >
            <option value="">Todos los estanques</option>
            {ponds.map((p) => (
              <option key={p.pond_id} value={p.pond_id}>
                {p.name || p.pond_id}
              </option>
            ))}
          </select>

          <div className="text-xs text-gray-500 flex items-center">
            {loading ? "Cargando…" : pondFilter ? `Estanque: ${pondFilter}` : "Todos los estanques"}
          </div>
        </div>

        {resolveError && (
          <div className="bg-white rounded-xl p-3 border border-orange-200 text-sm text-orange-700 flex items-center justify-between">
            <span>⚠️ {resolveError}</span>
            <button onClick={() => setResolveError(null)} className="ml-2 text-orange-400 hover:text-orange-600">✕</button>
          </div>
        )}

        {errMsg && (
          <div className="bg-white rounded-xl p-4 border border-red-200 text-sm text-red-600">
            ❌ {errMsg}
          </div>
        )}

        {/* Alerts List */}
        <div className="space-y-3">
          {filteredAlerts.length === 0 ? (
            <div className="bg-white rounded-xl p-12 shadow-sm border border-gray-200 text-center">
              <TriangleAlert className="w-12 h-12 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-500">{loading ? "Cargando alertas…" : "No hay alertas para este filtro"}</p>
            </div>
          ) : (
            filteredAlerts.map((alert, index) => {
              const colors = severityColors[alert.severity];
              const isSelected = selectedAlert?.id === alert.id;

              return (
                <motion.div
                  key={alert.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.03 }}
                  onClick={() => setSelectedAlert(alert)}
                  className={`cursor-pointer rounded-xl border-2 bg-white p-4 shadow-sm transition-all ${
                    isSelected
                      ? `${colors.border} ring-4 ${colors.ring}`
                      : "border-gray-200 hover:border-gray-300"
                  }`}
                >
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                    <div className="flex min-w-0 flex-1 items-start gap-3">
                      <div className={`${colors.bg} p-2 rounded-lg`}>
                        <TriangleAlert className={`w-5 h-5 ${colors.text}`} />
                      </div>

                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1 flex-wrap">
                          <h4 className="text-gray-900">{alert.type}</h4>
                          <span className={`px-2 py-0.5 rounded text-xs text-white ${colors.badge} uppercase`}>
                            {alert.severity}
                          </span>
                          <span className="px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-600 border border-gray-200">
                            {alert.pondName}
                          </span>
                        </div>

                        <div className="flex flex-wrap items-center gap-2 text-sm text-gray-500 sm:gap-4">
                          <span className="flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {alert.timestamp}
                          </span>
                          {alert.status === "pending" ? (
                            <span className="text-[#F1C40F] flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              Pendiente
                            </span>
                          ) : (
                            <span className="text-[#2ECC71] flex items-center gap-1">
                              <CheckCircle className="w-3 h-3" />
                              Resuelta
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    {alert.status === "pending" && canResolveAlert(currentUser) && (
                      <button
                        disabled={resolvingIds.has(alert.id)}
                        onClick={(e) => {
                          e.stopPropagation();
                          void handleResolve(alert);
                        }}
                        className="min-h-10 w-full rounded-lg bg-[#2ECC71] px-3 py-1.5 text-sm text-white transition-colors hover:bg-[#27AE60] disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
                      >
                        {resolvingIds.has(alert.id) ? "Resolviendo…" : "Resolver"}
                      </button>
                    )}
                  </div>
                </motion.div>
              );
            })
          )}
        </div>
      </div>

      {/* Alert Detail Panel */}
      <div className="lg:col-span-1">
        {selectedAlert ? (
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="rounded-xl border border-gray-200 bg-white p-4 shadow-lg lg:sticky lg:top-20 lg:p-6"
          >
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg text-gray-900">Detalle de Alerta</h3>
              <button
                onClick={() => setSelectedAlert(null)}
                className="p-1 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Tipo</p>
                <p className="text-gray-900">{selectedAlert.type}</p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Estanque</p>
                <p className="text-gray-900">{selectedAlert.pondName}</p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Severidad</p>
                <span
                  className={`px-3 py-1 rounded text-sm text-white ${
                    severityColors[selectedAlert.severity].badge
                  } uppercase inline-block`}
                >
                  {selectedAlert.severity}
                </span>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Fecha y Hora</p>
                <p className="text-gray-900">{selectedAlert.timestamp}</p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Estado</p>
                <p className={selectedAlert.status === "pending" ? "text-[#F1C40F]" : "text-[#2ECC71]"}>
                  {selectedAlert.status === "pending" ? "Pendiente" : "Resuelta"}
                </p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-2">Descripción</p>
                <p className="text-sm text-gray-700 leading-relaxed">{selectedAlert.description}</p>
              </div>

              <div className="p-4 bg-blue-50 rounded-lg border border-blue-100">
                <p className="text-xs text-blue-600 uppercase mb-2">Recomendación Operativa</p>
                <p className="text-sm text-gray-700 leading-relaxed">{selectedAlert.recommendation}</p>
              </div>

              {selectedAlert.status === "pending" && canResolveAlert(currentUser) && (
                <button
                  onClick={() => void handleResolve(selectedAlert)}
                  className="w-full px-4 py-3 bg-[#2ECC71] text-white rounded-lg hover:bg-[#27AE60] transition-colors flex items-center justify-center gap-2"
                >
                  <CheckCircle className="w-5 h-5" />
                  Marcar como Resuelta
                </button>
              )}
            </div>
          </motion.div>
        ) : (
          <div className="rounded-xl border border-gray-200 bg-white p-6 text-center shadow-lg lg:sticky lg:top-20 lg:p-12">
            <TriangleAlert className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500">Selecciona una alerta para ver los detalles</p>
          </div>
        )}
      </div>
    </div>
  );
}
