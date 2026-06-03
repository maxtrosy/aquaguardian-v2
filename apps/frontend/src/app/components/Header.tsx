import { useEffect, useMemo, useState } from "react";
import { Bell, ChevronDown, Clock, LogOut, Check } from "lucide-react";
import { motion, AnimatePresence } from "motion/react";

import {
  getPonds,
  getPondStatus,
  getPondAlerts,
  type PondInfo,
  type StatusResponse,
} from "../../services/pondService";

interface HeaderProps {
  selectedPond: string;
  onUserClick: () => void;
  onPondChange?: (pondId: string) => void;
  onLogout?: () => void;
  onAlertsClick?: () => void;
}

function safePondId(pondId: string) {
  return pondId.trim();
}

type BadgeModel = {
  label: string;
  wrap: string;
  text: string;
};

export function Header({
  selectedPond,
  onUserClick,
  onPondChange,
  onLogout,
  onAlertsClick,
}: HeaderProps) {
  const [showPondSelector, setShowPondSelector] = useState(false);

  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [liveTimestamp, setLiveTimestamp] = useState<string>("—");
  const [unreadAlertsCount, setUnreadAlertsCount] = useState<number>(0);

  // ✅ Guardamos status real del backend para Scenario/Phase + timestamp
  const [status, setStatus] = useState<StatusResponse | null>(null);

  // 1) Cargar estanques reales (GET /ponds)
  useEffect(() => {
    let alive = true;

    (async () => {
      try {
        const list = await getPonds();
        if (!alive) return;

        const safe = Array.isArray(list) ? list : [];
        setPonds(safe);

        // ✅ si no hay selectedPond o no existe, setea el primero real
        if (
          safe.length &&
          (!selectedPond || !safe.some((p) => p.pond_id === selectedPond))
        ) {
          onPondChange?.(safe[0].pond_id);
        }
      } catch {
        if (!alive) return;
        setPonds([]);
      }
    })();

    return () => {
      alive = false;
    };
  }, [selectedPond, onPondChange]);

  // 2) Status + alertas reales (GET /status + GET /alerts) con refresh
  useEffect(() => {
    if (!selectedPond) return;

    let alive = true;

    async function refresh() {
      try {
        const pond = safePondId(selectedPond);

        // ✅ 1 solo “tick” de refresh: status + alerts en paralelo
        const [s, alerts] = await Promise.all([
          getPondStatus(pond),
          getPondAlerts(pond, 200),
        ]);

        if (!alive) return;

        setStatus(s);
        setLiveTimestamp(new Date(s.timestamp).toLocaleString("es-CO"));

        setUnreadAlertsCount(Array.isArray(alerts) ? alerts.length : 0);
      } catch {
        if (!alive) return;
        setStatus(null);
        setLiveTimestamp("—");
        setUnreadAlertsCount(0);
      }
    }

    refresh();
    const t = setInterval(refresh, 5000);

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [selectedPond]);

  const currentPond = useMemo(() => {
    return (
      ponds.find((p) => p.pond_id === selectedPond) ?? (ponds[0] ?? null)
    );
  }, [ponds, selectedPond]);

  // ✅ Scenario: usa status.scenario si existe; si no, usa risk_level como fallback
  const scenarioBadge: BadgeModel = useMemo(() => {
    const raw = (
      (status as any)?.scenario ??
      status?.risk_level ??
      ""
    )
      .toString()
      .trim()
      .toLowerCase();

    if (!raw) {
      return {
        label: "—",
        wrap: "bg-gray-100 border border-gray-200",
        text: "text-gray-700",
      };
    }

    // Si backend manda "demo"
    if (raw.includes("demo")) {
      return {
        label: "DEMO",
        wrap: "bg-[#3FA9F5]/10 border border-[#3FA9F5]/30",
        text: "text-[#3FA9F5]",
      };
    }

    // Fallback por risk_level
    if (raw.includes("low") || raw.includes("bajo")) {
      return {
        label: "BAJO",
        wrap: "bg-emerald-50 border border-emerald-200",
        text: "text-emerald-700",
      };
    }
    if (raw.includes("medium") || raw.includes("medio")) {
      return {
        label: "MEDIO",
        wrap: "bg-amber-50 border border-amber-200",
        text: "text-amber-700",
      };
    }
    if (raw.includes("high") || raw.includes("alto")) {
      return {
        label: "ALTO",
        wrap: "bg-red-50 border border-red-200",
        text: "text-red-700",
      };
    }

    return {
      label: raw.toUpperCase(),
      wrap: "bg-gray-50 border border-gray-200",
      text: "text-gray-700",
    };
  }, [status]);

  // ✅ Phase: usa status.phase si existe; si no, usa system_state como fallback
  const phaseBadge: BadgeModel = useMemo(() => {
    const raw = (
      (status as any)?.phase ??
      status?.system_state ??
      ""
    )
      .toString()
      .trim()
      .toLowerCase();

    if (!raw) {
      return {
        label: "—",
        wrap: "bg-gray-100 border border-gray-200",
        text: "text-gray-700",
      };
    }

    // Mapeo típico de system_state
    if (raw.includes("normal")) {
      return {
        label: "NORMAL",
        wrap: "bg-slate-50 border border-slate-200",
        text: "text-slate-700",
      };
    }

    if (raw.includes("warning") || raw.includes("alert")) {
      return {
        label: "ALERTA",
        wrap: "bg-amber-50 border border-amber-200",
        text: "text-amber-700",
      };
    }

    if (raw.includes("critical") || raw.includes("crisis")) {
      return {
        label: "CRISIS",
        wrap: "bg-[#E74C3C]/10 border border-[#E74C3C]/30",
        text: "text-[#E74C3C]",
      };
    }

    return {
      label: raw.toUpperCase(),
      wrap: "bg-gray-50 border border-gray-200",
      text: "text-gray-700",
    };
  }, [status]);

  const handlePondChange = (pondId: string) => {
    onPondChange?.(pondId);
    setShowPondSelector(false);
  };

  return (
    <header className="h-16 bg-white border-b border-gray-200 fixed top-0 left-64 right-0 z-10 flex items-center justify-between px-6">
      <div className="flex items-center gap-4">
        {/* Pond Selector */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowPondSelector((v) => !v)}
            disabled={!ponds.length}
            className="flex items-center gap-2 px-4 py-2 bg-gray-50 border border-gray-200 rounded-lg hover:bg-gray-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span className="text-sm text-gray-700">Estanque:</span>
            <span className="font-semibold text-gray-900">
              {currentPond?.pond_id ?? "—"}
            </span>
            <ChevronDown
              className={`w-4 h-4 text-gray-500 transition-transform ${
                showPondSelector ? "rotate-180" : ""
              }`}
            />
          </button>

          {/* Pond Dropdown */}
          <AnimatePresence>
            {showPondSelector && ponds.length > 0 && (
              <>
                <div
                  className="fixed inset-0 z-10"
                  onClick={() => setShowPondSelector(false)}
                />

                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className="absolute top-full left-0 mt-2 w-64 bg-white border border-gray-200 rounded-lg shadow-xl overflow-hidden z-20"
                >
                  <div className="p-2 bg-gray-50 border-b border-gray-200">
                    <p className="text-xs text-gray-600 font-medium">
                      Seleccionar Estanque
                    </p>
                  </div>

                  <div className="max-h-64 overflow-y-auto">
                    {ponds.map((pond) => (
                      <button
                        key={pond.pond_id}
                        type="button"
                        onClick={() => handlePondChange(pond.pond_id)}
                        className={`w-full px-4 py-3 text-left hover:bg-gray-50 transition-colors flex items-center justify-between ${
                          selectedPond === pond.pond_id
                            ? "bg-[#3FA9F5]/10"
                            : ""
                        }`}
                      >
                        <div>
                          <p className="text-sm text-gray-900 font-medium">
                            {pond.pond_id}
                          </p>
                          <p className="text-xs text-gray-500">
                            {pond.status === "active" ? "● Activo" : "○ Inactivo"}
                            {pond.last_measurement
                              ? ` · ${new Date(
                                  pond.last_measurement
                                ).toLocaleString("es-CO")}`
                              : ""}
                          </p>
                        </div>
                        {selectedPond === pond.pond_id && (
                          <Check className="w-4 h-4 text-[#3FA9F5]" />
                        )}
                      </button>
                    ))}
                  </div>
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </div>

        {/* Scenario Badge (backend: scenario o fallback: risk_level) */}
        <div className={`px-3 py-1 rounded-md ${scenarioBadge.wrap}`}>
          <span className={`text-xs ${scenarioBadge.text}`}>
            Escenario:{" "}
            <span className="font-semibold">{scenarioBadge.label}</span>
          </span>
        </div>

        {/* Phase Badge (backend: phase o fallback: system_state) */}
        <div className={`px-3 py-1 rounded-md ${phaseBadge.wrap}`}>
          <span className={`text-xs ${phaseBadge.text}`}>
            Fase: <span className="font-semibold">{phaseBadge.label}</span>
          </span>
        </div>

        {/* Timestamp (real desde /status/{pond_id}) */}
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <Clock className="w-4 h-4" />
          <span>{liveTimestamp}</span>
        </div>
      </div>

      <div className="flex items-center gap-4">
        {/* Notifications (real desde /alerts/{pond_id}) */}
        <button
          onClick={onAlertsClick}
          className="relative p-2 hover:bg-gray-100 rounded-lg transition-colors group"
        >
          <Bell className="w-5 h-5 text-gray-600 group-hover:text-gray-900 transition-colors" />

          {unreadAlertsCount > 0 && (
            <>
              <span className="absolute top-1 right-1 w-2 h-2 bg-[#E74C3C] rounded-full animate-pulse" />
              <span className="absolute -top-1 -right-1 w-5 h-5 bg-[#E74C3C] text-white text-xs rounded-full flex items-center justify-center font-bold">
                {unreadAlertsCount}
              </span>
            </>
          )}

          <div className="absolute top-full right-0 mt-2 px-2 py-1 bg-gray-900 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none whitespace-nowrap">
            {unreadAlertsCount} alertas pendientes
          </div>
        </button>

        {onLogout && (
          <button
            onClick={onLogout}
            className="p-2 hover:bg-red-50 rounded-lg transition-colors group"
            title="Cerrar Sesión"
          >
            <LogOut className="w-5 h-5 text-gray-600 group-hover:text-[#E74C3C] transition-colors" />
          </button>
        )}

        <button
          onClick={onUserClick}
          className="flex items-center gap-3 pl-4 border-l border-gray-200 hover:bg-gray-50 rounded-lg pr-2 py-1 transition-colors group"
        >
          <div className="text-right">
            <p className="text-sm text-gray-900 group-hover:text-[#3FA9F5] transition-colors">
              Maria I. Gutierrez
            </p>
            <p className="text-xs text-gray-500">Operador Principal</p>
          </div>
          <div className="w-9 h-9 bg-gradient-to-br from-[#3FA9F5] to-[#0B2A4A] rounded-full flex items-center justify-center ring-2 ring-transparent group-hover:ring-[#3FA9F5]/30 transition-all">
            <span className="text-white text-sm">MG</span>
          </div>
        </button>
      </div>
    </header>
  );
}
