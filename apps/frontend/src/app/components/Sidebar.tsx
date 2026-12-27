import {
  ClipboardList,
  Cpu,
  Droplet,
  LayoutDashboard,
  Settings,
  TrendingUp,
  TriangleAlert,
  Users,
  Waves,
  type LucideIcon,
} from "lucide-react";
import type { AuthUser } from "../../services/authService";
import { isAdmin } from "../../utils/permissions";
import { Brand, cx, Tag } from "./kit";

interface SidebarProps {
  activeItem: string;
  onItemClick: (itemId: string) => void;
  systemOnline: boolean | null;
  sensorsActive: number;
  sensorsTotal: number;
  currentUser?: AuthUser | null;
}

type MenuItem = { id: string; label: string; icon: LucideIcon };

const MENU: MenuItem[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "trends", label: "Tendencias", icon: TrendingUp },
  { id: "alerts", label: "Alertas", icon: TriangleAlert },
  { id: "ponds", label: "Estanques", icon: Waves },
  { id: "pond-status", label: "Estado del estanque", icon: Droplet },
  { id: "edge-devices", label: "Dispositivos", icon: Cpu },
  { id: "settings", label: "Configuración", icon: Settings },
];

const ADMIN_MENU: MenuItem[] = [
  { id: "admin-users", label: "Usuarios", icon: Users },
  { id: "admin-audit", label: "Auditoría", icon: ClipboardList },
];

/** Contenido del menu. En escritorio vive fijo a la izquierda; en celular, dentro de un panel. */
export function Sidebar({
  activeItem,
  onItemClick,
  systemOnline,
  sensorsActive,
  sensorsTotal,
  currentUser,
}: SidebarProps) {
  const renderItem = ({ id, label, icon: Icon }: MenuItem) => {
    const active = activeItem === id;
    return (
      <li key={id}>
        <button
          type="button"
          onClick={() => onItemClick(id)}
          aria-current={active ? "page" : undefined}
          className={cx(
            "flex min-h-11 w-full items-center gap-3 rounded-control px-3 text-left text-base transition-colors",
            active ? "bg-ink font-semibold text-white" : "text-ink hover:bg-line active:bg-edge/40"
          )}
        >
          <Icon className={cx("h-5 w-5 shrink-0", !active && "text-soft")} aria-hidden="true" />
          {label}
        </button>
      </li>
    );
  };

  return (
    <div className="flex min-h-full flex-col bg-side">
      <h1 className="px-5 pb-3 pt-4">
        <Brand />
      </h1>

      <nav className="flex-1 px-2 py-2" aria-label="Navegación principal">
        <ul className="space-y-0.5">{MENU.map(renderItem)}</ul>
        {isAdmin(currentUser) && (
          <>
            <p className="px-3 pb-1 pt-5 text-sm text-soft" id="nav-admin">
              Administración
            </p>
            <ul className="space-y-0.5" aria-labelledby="nav-admin">
              {ADMIN_MENU.map(renderItem)}
            </ul>
          </>
        )}
      </nav>

      <div className="space-y-2 border-t border-edge/40 px-5 py-4 text-sm">
        {systemOnline === null ? (
          <Tag tone="off">Conectando</Tag>
        ) : (
          <Tag tone={systemOnline ? "ok" : "crit"}>{systemOnline ? "Servidor conectado" : "Sin conexión al servidor"}</Tag>
        )}
        {systemOnline && (
          <p className="text-soft">
            {sensorsTotal === 0
              ? "Sin dispositivos registrados"
              : `${sensorsActive} de ${sensorsTotal} dispositivos en línea`}
          </p>
        )}
      </div>
    </div>
  );
}
