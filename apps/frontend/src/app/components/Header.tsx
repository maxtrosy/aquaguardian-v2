import { useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Bell, Check, ChevronDown, Clock, LogOut, Menu } from "lucide-react";

import {
  getPondAlerts,
  getPonds,
  getPondStatus,
  type PondInfo,
  type StatusResponse,
} from "../../services/pondService";
import { getAuthUser, getMe, type AuthUser } from "../../services/authService";
import { formatDateTime } from "../../utils/date";

interface HeaderProps {
  selectedPond: string;
  onMenuClick?: () => void;
  onUserClick: () => void;
  onPondChange?: (pondId: string) => void;
  onLogout?: () => void;
  onAlertsClick?: () => void;
  sessionKey?: string;
}

type BadgeModel = {
  label: string;
  wrap: string;
  text: string;
};

function safePondId(pondId: string) {
  return pondId.trim();
}

function initialsFor(name: string) {
  const initials = name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
  return initials || "AG";
}

export function Header({
  selectedPond,
  onMenuClick,
  onUserClick,
  onPondChange,
  onLogout,
  onAlertsClick,
  sessionKey,
}: HeaderProps) {
  const [showPondSelector, setShowPondSelector] = useState(false);
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [currentDateTime, setCurrentDateTime] = useState<string>(() => formatDateTime(new Date()));
  const [unreadAlertsCount, setUnreadAlertsCount] = useState<number>(0);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(() => getAuthUser());

  useEffect(() => {
    const updateCurrentDateTime = () => setCurrentDateTime(formatDateTime(new Date()));

    updateCurrentDateTime();
    const timer = window.setInterval(updateCurrentDateTime, 1000);

    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    let alive = true;
    setCurrentUser(getAuthUser());

    getMe()
      .then((user) => {
        if (alive) setCurrentUser(user);
      })
      .catch(() => {
        if (alive) setCurrentUser(getAuthUser());
      });

    return () => {
      alive = false;
    };
  }, [sessionKey]);

  useEffect(() => {
    let alive = true;

    (async () => {
      try {
        const list = await getPonds();
        if (!alive) return;

        const safe = Array.isArray(list) ? list : [];
        setPonds(safe);

        if (safe.length && (!selectedPond || !safe.some((p) => p.pond_id === selectedPond))) {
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
  }, [selectedPond, onPondChange, sessionKey]);

  useEffect(() => {
    if (!selectedPond) {
      setStatus(null);
      setUnreadAlertsCount(0);
      return;
    }

    let alive = true;

    async function refresh() {
      try {
        const pond = safePondId(selectedPond);
        const [nextStatus, alerts] = await Promise.all([getPondStatus(pond), getPondAlerts(pond, 200)]);

        if (!alive) return;
        setStatus(nextStatus);
        setUnreadAlertsCount(Array.isArray(alerts) ? alerts.length : 0);
      } catch {
        if (!alive) return;
        setStatus(null);
        setUnreadAlertsCount(0);
      }
    }

    refresh();
    const t = window.setInterval(refresh, 5000);

    return () => {
      alive = false;
      window.clearInterval(t);
    };
  }, [selectedPond, sessionKey]);

  const currentPond = useMemo(() => {
    return ponds.find((p) => p.pond_id === selectedPond) ?? ponds[0] ?? null;
  }, [ponds, selectedPond]);

  const scenarioBadge: BadgeModel = useMemo(() => {
    const raw = ((status as any)?.scenario ?? status?.risk_level ?? "").toString().trim().toLowerCase();
    if (!raw) return { label: "-", wrap: "bg-gray-100 border border-gray-200", text: "text-gray-700" };
    if (raw.includes("low") || raw.includes("bajo")) return { label: "BAJO", wrap: "bg-emerald-50 border border-emerald-200", text: "text-emerald-700" };
    if (raw.includes("medium") || raw.includes("medio")) return { label: "MEDIO", wrap: "bg-amber-50 border border-amber-200", text: "text-amber-700" };
    if (raw.includes("high") || raw.includes("alto")) return { label: "ALTO", wrap: "bg-red-50 border border-red-200", text: "text-red-700" };
    return { label: raw.toUpperCase(), wrap: "bg-gray-50 border border-gray-200", text: "text-gray-700" };
  }, [status]);

  const phaseBadge: BadgeModel = useMemo(() => {
    const raw = ((status as any)?.phase ?? status?.system_state ?? "").toString().trim().toLowerCase();
    if (!raw) return { label: "-", wrap: "bg-gray-100 border border-gray-200", text: "text-gray-700" };
    if (raw.includes("normal")) return { label: "NORMAL", wrap: "bg-slate-50 border border-slate-200", text: "text-slate-700" };
    if (raw.includes("warning") || raw.includes("alert")) return { label: "ALERTA", wrap: "bg-amber-50 border border-amber-200", text: "text-amber-700" };
    if (raw.includes("critical") || raw.includes("crisis")) return { label: "CRISIS", wrap: "bg-red-50 border border-red-200", text: "text-red-700" };
    return { label: raw.toUpperCase(), wrap: "bg-gray-50 border border-gray-200", text: "text-gray-700" };
  }, [status]);

  const handlePondChange = (pondId: string) => {
    onPondChange?.(pondId);
    setShowPondSelector(false);
  };

  const displayName = currentUser?.name || currentUser?.full_name || "Usuario";
  const displayEmail = currentUser?.email || "Sin correo";
  const displayRole = currentUser?.role || "Sin rol";
  const initials = initialsFor(displayName);

  return (
    <header className="fixed left-0 right-0 top-0 z-30 flex min-h-16 flex-col gap-2 border-b border-gray-200 bg-white px-4 py-2 md:left-64 md:h-16 md:flex-row md:items-center md:justify-between md:px-6 md:py-0">
      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2 md:gap-4">
        {onMenuClick && (
          <button
            type="button"
            onClick={onMenuClick}
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-gray-200 bg-white text-gray-700 hover:bg-gray-50 md:hidden"
            aria-label="Abrir menu"
          >
            <Menu className="h-5 w-5" />
          </button>
        )}
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowPondSelector((v) => !v)}
            disabled={!ponds.length}
            className="flex min-h-10 max-w-[calc(100vw-5.5rem)] items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 transition-colors hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-50 sm:max-w-none md:px-4"
          >
            <span className="hidden text-sm text-gray-700 sm:inline">Estanque:</span>
            <span className="truncate font-semibold text-gray-900">{currentPond?.pond_id ?? "-"}</span>
            <ChevronDown className={`w-4 h-4 text-gray-500 transition-transform ${showPondSelector ? "rotate-180" : ""}`} />
          </button>

          <AnimatePresence>
            {showPondSelector && ponds.length > 0 && (
              <>
                <div className="fixed inset-0 z-10" onClick={() => setShowPondSelector(false)} />
                <motion.div
                  initial={{ opacity: 0, y: -10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className="absolute left-0 top-full z-20 mt-2 w-[calc(100vw-2rem)] max-w-72 overflow-hidden rounded-lg border border-gray-200 bg-white shadow-xl"
                >
                  <div className="p-2 bg-gray-50 border-b border-gray-200">
                    <p className="text-xs text-gray-600 font-medium">Seleccionar Estanque</p>
                  </div>

                  <div className="max-h-64 overflow-y-auto">
                    {ponds.map((pond) => (
                      <button
                        key={pond.pond_id}
                        type="button"
                        onClick={() => handlePondChange(pond.pond_id)}
                        className={`w-full px-4 py-3 text-left hover:bg-gray-50 transition-colors flex items-center justify-between ${
                          selectedPond === pond.pond_id ? "bg-[#3FA9F5]/10" : ""
                        }`}
                      >
                        <div>
                          <p className="text-sm text-gray-900 font-medium">{pond.name || pond.pond_id}</p>
                          <p className="text-xs text-gray-500">
                            {pond.pond_id}
                            {pond.last_measurement ? ` · ${formatDateTime(pond.last_measurement)}` : ""}
                          </p>
                        </div>
                        {selectedPond === pond.pond_id && <Check className="w-4 h-4 text-[#3FA9F5]" />}
                      </button>
                    ))}
                  </div>
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </div>

        <div className={`hidden rounded-md px-3 py-1 sm:block ${scenarioBadge.wrap}`}>
          <span className={`text-xs ${scenarioBadge.text}`}>
            Escenario: <span className="font-semibold">{scenarioBadge.label}</span>
          </span>
        </div>

        <div className={`hidden rounded-md px-3 py-1 sm:block ${phaseBadge.wrap}`}>
          <span className={`text-xs ${phaseBadge.text}`}>
            Fase: <span className="font-semibold">{phaseBadge.label}</span>
          </span>
        </div>

        <div className="hidden items-center gap-2 text-sm text-gray-600 lg:flex">
          <Clock className="w-4 h-4" />
          <span>{currentDateTime}</span>
        </div>
      </div>

      <div className="flex w-full items-center justify-between gap-2 md:w-auto md:justify-end md:gap-4">
        <div className="flex items-center gap-2 sm:hidden">
          <div className={`rounded-md px-2 py-1 ${scenarioBadge.wrap}`}>
            <span className={`text-[11px] ${scenarioBadge.text}`}>{scenarioBadge.label}</span>
          </div>
          <div className={`rounded-md px-2 py-1 ${phaseBadge.wrap}`}>
            <span className={`text-[11px] ${phaseBadge.text}`}>{phaseBadge.label}</span>
          </div>
        </div>

        <div className="ml-auto flex items-center gap-2 md:ml-0 md:gap-4">
        <button onClick={onAlertsClick} className="relative rounded-lg p-2 transition-colors hover:bg-gray-100 group" aria-label="Ver alertas">
          <Bell className="w-5 h-5 text-gray-600 group-hover:text-gray-900 transition-colors" />
          {unreadAlertsCount > 0 && (
            <>
              <span className="absolute top-1 right-1 w-2 h-2 bg-[#E74C3C] rounded-full animate-pulse" />
              <span className="absolute -top-1 -right-1 w-5 h-5 bg-[#E74C3C] text-white text-xs rounded-full flex items-center justify-center font-bold">
                {unreadAlertsCount}
              </span>
            </>
          )}
        </button>

        {onLogout && (
          <button onClick={onLogout} className="p-2 hover:bg-red-50 rounded-lg transition-colors group" title="Cerrar Sesión">
            <LogOut className="w-5 h-5 text-gray-600 group-hover:text-[#E74C3C] transition-colors" />
          </button>
        )}

        <button
          onClick={onUserClick}
          className="flex min-w-0 items-center gap-2 rounded-lg border-l border-gray-200 py-1 pl-2 pr-1 transition-colors hover:bg-gray-50 group sm:gap-3 sm:pl-4 sm:pr-2"
        >
          <div className="hidden max-w-56 text-right sm:block">
            <p className="text-sm text-gray-900 group-hover:text-[#3FA9F5] transition-colors truncate">{displayName}</p>
            <p className="text-xs text-gray-500 truncate">
              {displayEmail} · {displayRole}
            </p>
          </div>
          <div className="w-9 h-9 bg-gradient-to-br from-[#3FA9F5] to-[#0B2A4A] rounded-full flex items-center justify-center ring-2 ring-transparent group-hover:ring-[#3FA9F5]/30 transition-all">
            <span className="text-white text-sm">{initials}</span>
          </div>
        </button>
        </div>
      </div>
    </header>
  );
}
