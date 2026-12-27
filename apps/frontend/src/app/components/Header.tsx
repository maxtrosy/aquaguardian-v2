import { useEffect, useMemo, useState } from "react";
import { Bell, LogOut, Menu } from "lucide-react";

import {
  getPondAlerts,
  getPonds,
  getPondStatus,
  type PondInfo,
  type StatusResponse,
} from "../../services/pondService";
import { getAuthUser, getMe, type AuthUser } from "../../services/authService";
import { getRoleLabel } from "../../utils/permissions";
import { labelOf, toneOf } from "../../utils/states";
import { refreshWhileVisible } from "../../utils/polling";
import { cx, IconButton, selectClass, Tag } from "./kit";

interface HeaderProps {
  selectedPond: string;
  onMenuClick: () => void;
  onUserClick: () => void;
  onPondChange: (pondId: string) => void;
  onLogout: () => void;
  onAlertsClick: () => void;
  sessionKey?: string;
}

export function initialsFor(name: string) {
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
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [openAlerts, setOpenAlerts] = useState(0);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(() => getAuthUser());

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
          onPondChange(safe[0].pond_id);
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
      setOpenAlerts(0);
      return;
    }

    let alive = true;

    async function refresh() {
      try {
        const pond = selectedPond.trim();
        const [nextStatus, alerts] = await Promise.all([getPondStatus(pond), getPondAlerts(pond, 200)]);

        if (!alive) return;
        setStatus(nextStatus);
        setOpenAlerts(Array.isArray(alerts) ? alerts.filter((a) => !a.resolved).length : 0);
      } catch {
        if (!alive) return;
        setStatus(null);
        setOpenAlerts(0);
      }
    }

    refresh();
    const stop = refreshWhileVisible(refresh);

    return () => {
      alive = false;
      stop();
    };
  }, [selectedPond, sessionKey]);

  const currentPond = useMemo(
    () => ponds.find((p) => p.pond_id === selectedPond) ?? ponds[0] ?? null,
    [ponds, selectedPond]
  );

  const displayName = currentUser?.name || currentUser?.full_name || "Usuario";

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-2 border-b border-line bg-panel px-2 sm:px-4 md:px-6">
      <IconButton label="Abrir menu" icon={Menu} onClick={onMenuClick} className="md:hidden" />

      <div className="min-w-0 flex-1 sm:max-w-64">
        <select
          aria-label="Estanque"
          value={currentPond?.pond_id ?? ""}
          onChange={(event) => onPondChange(event.target.value)}
          disabled={!ponds.length}
          className={cx(selectClass, "font-semibold")}
        >
          {!ponds.length && <option value="">Sin estanques</option>}
          {ponds.map((pond) => (
            <option key={pond.pond_id} value={pond.pond_id}>
              {pond.name || pond.pond_id}
            </option>
          ))}
        </select>
      </div>

      {status && (
        <span className="hidden sm:block">
          <Tag tone={toneOf(status.system_state)}>{labelOf(status.system_state)}</Tag>
        </span>
      )}

      <div className="ml-auto flex shrink-0 items-center gap-1">
        <button
          type="button"
          onClick={onAlertsClick}
          aria-label={openAlerts ? `Ver alertas, ${openAlerts} sin resolver` : "Ver alertas"}
          className="relative inline-flex h-11 min-w-11 items-center justify-center gap-1 rounded-control px-2 text-soft transition-colors hover:bg-side hover:text-ink"
        >
          <Bell className="h-5 w-5" aria-hidden="true" />
          {openAlerts > 0 && (
            <span className="rounded-tag bg-crit px-1.5 text-sm font-bold text-white">{openAlerts}</span>
          )}
        </button>

        <button
          type="button"
          onClick={onUserClick}
          aria-label={`Abrir perfil de ${displayName}`}
          className="flex h-11 min-w-11 items-center justify-center gap-2.5 rounded-control px-1.5 text-left transition-colors hover:bg-side"
        >
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-action-tint text-sm font-bold text-action-deep">
            {initialsFor(displayName)}
          </span>
          <span className="hidden max-w-44 lg:block">
            <span className="block truncate text-sm font-semibold leading-tight text-ink">{displayName}</span>
            <span className="block truncate text-xs leading-tight text-soft">{getRoleLabel(currentUser?.role)}</span>
          </span>
        </button>

        <IconButton label="Cerrar sesión" icon={LogOut} onClick={onLogout} className="max-sm:hidden" />
      </div>
    </header>
  );
}
