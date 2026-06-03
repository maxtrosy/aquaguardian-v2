import { useEffect, useMemo, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  X,
  AlertTriangle,
  AlertCircle,
  Info,
  CheckCircle,
  Trash2,
  Filter,
  Bell,
  Brain,
  Thermometer,
  Droplet,
  Wind,
  Activity,
} from "lucide-react";

import { getPondAlerts, type AlertRow } from "../../services/pondService";
import { formatDateTime } from "../../utils/date";

interface Alert {
  id: string;
  type: "critical" | "warning" | "info" | "ai-prediction";
  title: string;
  message: string;
  timestamp: string;
  sensor?: string;
  read: boolean;
  icon: "temperature" | "ph" | "oxygen" | "ammonia" | "ai" | "system";
}

interface AlertsPanelProps {
  isOpen: boolean;
  onClose: () => void;
  pondId: string; // ✅ viene del selector del Header (selectedPond)
}

function severityToType(severity: string): Alert["type"] {
  const s = (severity || "").toLowerCase();

  // IA / modelo
  if (s.includes("ai") || s.includes("model") || s.includes("pred") || s.includes("prediction")) {
    return "ai-prediction";
  }

  // crítico
  if (s.includes("critical") || s.includes("crit") || s.includes("high") || s.includes("severe")) {
    return "critical";
  }

  // info
  if (s.includes("info") || s.includes("low") || s.includes("ok") || s.includes("normal")) {
    return "info";
  }

  // warning por defecto
  return "warning";
}

function typeToIcon(type: Alert["type"]): Alert["icon"] {
  if (type === "ai-prediction") return "ai";
  return "system";
}

function buildTitle(type: Alert["type"], severity: string) {
  if (type === "ai-prediction") return `Predicción IA (${severity})`;
  if (type === "critical") return `Alerta Crítica (${severity})`;
  if (type === "warning") return `Advertencia (${severity})`;
  return `Info (${severity})`;
}

function buildMessage(row: AlertRow, type: Alert["type"]) {
  const score =
    row.anomaly_score === undefined || row.anomaly_score === null
      ? null
      : Number(row.anomaly_score);

  if (type === "ai-prediction") {
    return score != null
      ? `El sistema detectó una señal predictiva. Puntaje de anomalía: ${score.toFixed(3)}.`
      : `El sistema detectó una señal predictiva basada en el comportamiento reciente.`;
  }

  if (type === "critical") {
    return score != null
      ? `Se detectó una condición crítica. Puntaje de anomalía: ${score.toFixed(3)}. Requiere atención inmediata.`
      : `Se detectó una condición crítica. Requiere atención inmediata.`;
  }

  if (type === "warning") {
    return score != null
      ? `Se detectó una advertencia. Puntaje de anomalía: ${score.toFixed(3)}.`
      : `Se detectó una advertencia.`;
  }

  return score != null
    ? `Evento informativo registrado. Puntaje de anomalía: ${score.toFixed(3)}.`
    : `Evento informativo registrado.`;
}

function toUiAlert(row: AlertRow, idx: number, readIds: Set<string>): Alert {
  const type = severityToType(row.severity);
  const icon = typeToIcon(type);

  const baseId = `${row.timestamp}-${row.severity}-${row.anomaly_score ?? "na"}-${idx}`;
  const ts = formatDateTime(row.timestamp);

  return {
    id: baseId,
    type,
    title: buildTitle(type, row.severity),
    message: buildMessage(row, type),
    timestamp: ts,
    sensor: type === "ai-prediction" ? "AI-Model" : "Sistema",
    read: readIds.has(baseId),
    icon,
  };
}

export function AlertsPanel({ isOpen, onClose, pondId }: AlertsPanelProps) {
  const [filterType, setFilterType] = useState<
    "all" | "critical" | "warning" | "info" | "ai-prediction"
  >("all");

  // ✅ datos reales backend
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(false);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  // ✅ estado local (sin endpoint de “read/delete”)
  const [readIds, setReadIds] = useState<Set<string>>(() => new Set());
  const [deletedIds, setDeletedIds] = useState<Set<string>>(() => new Set());

  const getAlertIcon = (icon: Alert["icon"]) => {
    switch (icon) {
      case "temperature":
        return <Thermometer className="w-5 h-5" />;
      case "ph":
        return <Droplet className="w-5 h-5" />;
      case "oxygen":
        return <Wind className="w-5 h-5" />;
      case "ammonia":
        return <Activity className="w-5 h-5" />;
      case "ai":
        return <Brain className="w-5 h-5" />;
      case "system":
        return <Info className="w-5 h-5" />;
      default:
        return <Bell className="w-5 h-5" />;
    }
  };

  const getAlertColor = (type: Alert["type"]) => {
    switch (type) {
      case "critical":
        return {
          bg: "bg-[#E74C3C]/10",
          border: "border-[#E74C3C]/30",
          text: "text-[#E74C3C]",
          icon: <AlertTriangle className="w-5 h-5" />,
        };
      case "warning":
        return {
          bg: "bg-[#F1C40F]/10",
          border: "border-[#F1C40F]/30",
          text: "text-[#F1C40F]",
          icon: <AlertCircle className="w-5 h-5" />,
        };
      case "ai-prediction":
        return {
          bg: "bg-[#3FA9F5]/10",
          border: "border-[#3FA9F5]/30",
          text: "text-[#3FA9F5]",
          icon: <Brain className="w-5 h-5" />,
        };
      case "info":
        return {
          bg: "bg-[#2ECC71]/10",
          border: "border-[#2ECC71]/30",
          text: "text-[#2ECC71]",
          icon: <CheckCircle className="w-5 h-5" />,
        };
    }
  };

  // ✅ cargar alertas reales del backend (/alerts/{pondId})
  useEffect(() => {
    if (!isOpen) return;

    let alive = true;

    async function load() {
      if (!pondId) {
        setAlerts([]);
        setErrMsg(null);
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setErrMsg(null);

        const rows = await getPondAlerts(pondId, 200);
        if (!alive) return;

        const safeRows = Array.isArray(rows) ? rows : [];

        // aplicar deleted + read (local)
        setAlerts(() => {
          const mapped = safeRows.map((r, i) => toUiAlert(r, i, readIds));
          return mapped.filter((a) => !deletedIds.has(a.id));
        });
      } catch (e: any) {
        if (!alive) return;
        setAlerts([]);
        setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando alertas");
      } finally {
        if (!alive) return;
        setLoading(false);
      }
    }

    load();
    const t = setInterval(load, 5000); // refresco “casi real-time”

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [isOpen, pondId, readIds, deletedIds]);

  const markAsRead = (id: string) => {
    setReadIds((prev) => new Set(prev).add(id));
    setAlerts((prev) => prev.map((a) => (a.id === id ? { ...a, read: true } : a)));
  };

  const deleteAlert = (id: string) => {
    setDeletedIds((prev) => new Set(prev).add(id));
    setAlerts((prev) => prev.filter((a) => a.id !== id));
  };

  const markAllAsRead = () => {
    setReadIds((prev) => {
      const next = new Set(prev);
      alerts.forEach((a) => next.add(a.id));
      return next;
    });
    setAlerts((prev) => prev.map((a) => ({ ...a, read: true })));
  };

  const filteredAlerts = useMemo(() => {
    const base = filterType === "all" ? alerts : alerts.filter((a) => a.type === filterType);
    return base;
  }, [alerts, filterType]);

  const unreadCount = useMemo(() => alerts.filter((a) => !a.read).length, [alerts]);

  const counts = useMemo(() => {
    return {
      critical: alerts.filter((a) => a.type === "critical").length,
      warning: alerts.filter((a) => a.type === "warning").length,
      ai: alerts.filter((a) => a.type === "ai-prediction").length,
      info: alerts.filter((a) => a.type === "info").length,
    };
  }, [alerts]);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Overlay */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40"
          />

          {/* Panel */}
          <motion.div
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 200 }}
            className="fixed right-0 top-0 h-screen w-full md:w-[500px] bg-white shadow-2xl z-50 overflow-y-auto"
          >
            {/* Header */}
            <div className="sticky top-0 bg-gradient-to-r from-[#0B2A4A] to-[#0E3A5D] p-6 z-10">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <Bell className="w-6 h-6 text-white" />
                  <div>
                    <h2 className="text-xl text-white">Alertas del Sistema</h2>
                    <p className="text-white/70 text-sm">
                      {pondId ? `Estanque: ${pondId} · ` : ""}
                      {unreadCount} {unreadCount === 1 ? "alerta no leída" : "alertas no leídas"}
                      {loading ? " · cargando…" : ""}
                    </p>
                  </div>
                </div>
                <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg transition-colors">
                  <X className="w-5 h-5 text-white" />
                </button>
              </div>

              {/* Actions */}
              <div className="flex gap-2">
                <button
                  onClick={markAllAsRead}
                  className="flex-1 px-4 py-2 bg-white/10 hover:bg-white/20 text-white rounded-lg transition-colors text-sm font-medium"
                  disabled={!alerts.length}
                >
                  Marcar todo como leído
                </button>
              </div>

              {errMsg && <div className="mt-3 text-sm text-red-200">❌ {errMsg}</div>}
            </div>

            {/* Filters */}
            <div className="p-4 bg-gray-50 border-b border-gray-200">
              <div className="flex items-center gap-2 mb-2">
                <Filter className="w-4 h-4 text-gray-500" />
                <span className="text-xs text-gray-600 font-medium uppercase">Filtrar por tipo</span>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => setFilterType("all")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    filterType === "all"
                      ? "bg-[#0B2A4A] text-white"
                      : "bg-white text-gray-700 hover:bg-gray-100 border border-gray-200"
                  }`}
                >
                  Todas ({alerts.length})
                </button>
                <button
                  onClick={() => setFilterType("critical")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    filterType === "critical"
                      ? "bg-[#E74C3C] text-white"
                      : "bg-white text-gray-700 hover:bg-gray-100 border border-gray-200"
                  }`}
                >
                  Críticas ({counts.critical})
                </button>
                <button
                  onClick={() => setFilterType("warning")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    filterType === "warning"
                      ? "bg-[#F1C40F] text-white"
                      : "bg-white text-gray-700 hover:bg-gray-100 border border-gray-200"
                  }`}
                >
                  Advertencias ({counts.warning})
                </button>
                <button
                  onClick={() => setFilterType("ai-prediction")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    filterType === "ai-prediction"
                      ? "bg-[#3FA9F5] text-white"
                      : "bg-white text-gray-700 hover:bg-gray-100 border border-gray-200"
                  }`}
                >
                  IA ({counts.ai})
                </button>
                <button
                  onClick={() => setFilterType("info")}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    filterType === "info"
                      ? "bg-[#2ECC71] text-white"
                      : "bg-white text-gray-700 hover:bg-gray-100 border border-gray-200"
                  }`}
                >
                  Info ({counts.info})
                </button>
              </div>
            </div>

            {/* Alerts List */}
            <div className="p-4 space-y-3">
              {!pondId ? (
                <div className="text-center py-12">
                  <Bell className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                  <p className="text-gray-500">Selecciona un estanque para ver alertas</p>
                </div>
              ) : filteredAlerts.length === 0 ? (
                <div className="text-center py-12">
                  <Bell className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                  <p className="text-gray-500">
                    {loading ? "Cargando alertas…" : "No hay alertas de este tipo"}
                  </p>
                </div>
              ) : (
                filteredAlerts.map((alert) => {
                  const colors = getAlertColor(alert.type);
                  return (
                    <motion.div
                      key={alert.id}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      className={`relative p-4 rounded-lg border-2 ${colors.bg} ${colors.border} ${
                        !alert.read ? "ring-2 ring-offset-2 " + colors.border : ""
                      } group hover:shadow-md transition-all`}
                    >
                      {/* Unread indicator */}
                      {!alert.read && (
                        <div
                          className={`absolute top-3 right-3 w-2.5 h-2.5 rounded-full ${colors.text.replace(
                            "text-",
                            "bg-"
                          )}`}
                        />
                      )}

                      {/* Header */}
                      <div className="flex items-start gap-3 mb-2">
                        <div className={`p-2 rounded-lg ${colors.bg} ${colors.text}`}>
                          {getAlertIcon(alert.icon)}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <h3 className="text-sm font-semibold text-gray-900">{alert.title}</h3>
                          </div>
                          <p className="text-xs text-gray-600 mb-2">{alert.message}</p>

                          {/* Metadata */}
                          <div className="flex items-center gap-3 text-xs text-gray-500">
                            <span className="flex items-center gap-1">
                              <span className="font-medium">{alert.sensor}</span>
                            </span>
                            <span>•</span>
                            <span>{alert.timestamp}</span>
                          </div>
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="flex items-center gap-2 mt-3 pt-3 border-t border-gray-200">
                        {!alert.read && (
                          <button
                            onClick={() => markAsRead(alert.id)}
                            className="px-3 py-1.5 text-xs bg-white border border-gray-200 rounded hover:bg-gray-50 transition-colors font-medium"
                          >
                            Marcar como leída
                          </button>
                        )}
                        <button
                          onClick={() => deleteAlert(alert.id)}
                          className="ml-auto p-1.5 text-gray-400 hover:text-[#E74C3C] hover:bg-[#E74C3C]/10 rounded transition-colors"
                          title="Eliminar (local)"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </motion.div>
                  );
                })
              )}
            </div>

            {/* Footer Stats */}
            <div className="sticky bottom-0 bg-gray-50 border-t border-gray-200 p-4">
              <div className="grid grid-cols-4 gap-2 text-center">
                <div>
                  <p className="text-xs text-gray-500">Críticas</p>
                  <p className="text-lg font-bold text-[#E74C3C]">{counts.critical}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500">Advertencias</p>
                  <p className="text-lg font-bold text-[#F1C40F]">{counts.warning}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500">IA</p>
                  <p className="text-lg font-bold text-[#3FA9F5]">{counts.ai}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500">Info</p>
                  <p className="text-lg font-bold text-[#2ECC71]">{counts.info}</p>
                </div>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
