import { useMemo } from "react";
import {
  LayoutDashboard,
  TrendingUp,
  TriangleAlert,
  Droplet,
  Cpu,
  Settings,
  ChevronRight,
  Waves, // ✅ NUEVO (icono para Estanques)
  ShieldCheck,
  Users,
  ClipboardList,
} from "lucide-react";
import { motion } from "motion/react";
import type { AuthUser } from "../../services/authService";
import { isAdmin } from "../../utils/permissions";

interface SidebarProps {
  activeItem: string;
  onItemClick: (itemId: string) => void;

  // ✅ opcionales (si luego quieres conectarlo al backend)
  systemOnline?: boolean;
  sensorsActive?: number;
  sensorsTotal?: number;
  aiStatus?: "OK" | "DEGRADED" | "OFFLINE";
  currentUser?: AuthUser | null;
}

type MenuItem = {
  id: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
};

export function Sidebar({
  activeItem,
  onItemClick,
  systemOnline = true,
  sensorsActive = 6,
  sensorsTotal = 6,
  aiStatus = "OK",
  currentUser,
}: SidebarProps) {
  const menuItems: MenuItem[] = useMemo(
    () => [
      { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
      { id: "trends", label: "Tendencias", icon: TrendingUp },
      { id: "alerts", label: "Alertas", icon: TriangleAlert },

      // ✅ NUEVO: Gestión/CRUD de estanques
      { id: "ponds", label: "Estanques", icon: Waves },

      { id: "pond-status", label: "Estado del Estanque", icon: Droplet },
      { id: "edge-devices", label: "Dispositivos Edge", icon: Cpu },
      { id: "settings", label: "Configuración", icon: Settings },
    ],
    []
  );

  const adminItems: MenuItem[] = useMemo(
    () => [
      { id: "admin-users", label: "Usuarios", icon: Users },
      { id: "admin-audit", label: "Auditoria", icon: ClipboardList },
    ],
    []
  );

  const onlineDot = systemOnline ? "bg-[#2ECC71]" : "bg-[#E74C3C]";
  const onlineText = systemOnline ? "Online" : "Offline";
  const onlineTextColor = systemOnline ? "text-[#2ECC71]" : "text-[#E74C3C]";

  const aiText =
    aiStatus === "OK" ? "Estable" : aiStatus === "DEGRADED" ? "Degradada" : "Sin conexión";

  // accesibilidad: navegación por teclado
  const handleKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, id: string) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onItemClick(id);
    }
  };

  return (
    <aside className="fixed left-0 top-0 z-50 h-screen w-64 overflow-y-auto border-r border-white/10 bg-gradient-to-b from-[#0B2A4A] via-[#0E3A5D] to-[#0B2A4A] shadow-2xl">
      {/* Decorative */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-20 -left-20 w-40 h-40 bg-[#3FA9F5] rounded-full blur-3xl opacity-10" />
        <div className="absolute top-1/2 -right-20 w-40 h-40 bg-[#2ECC71] rounded-full blur-3xl opacity-10" />
        <div className="absolute bottom-20 left-10 w-32 h-32 bg-[#F1C40F] rounded-full blur-3xl opacity-10" />
      </div>

      {/* Header */}
      <div className="p-6 border-b border-white/10 relative z-10">
        <div className="flex items-center gap-3">
          <motion.div
            initial={{ rotate: 0 }}
            animate={{ rotate: 360 }}
            transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
            className="w-12 h-12 bg-gradient-to-br from-[#3FA9F5] to-[#2ECC71] rounded-xl flex items-center justify-center shadow-lg"
            aria-hidden="true"
          >
            <Droplet className="w-6 h-6 text-white" />
          </motion.div>

          <div className="min-w-0">
            <h1 className="text-white font-semibold text-lg leading-tight">AquaGuardian</h1>
            <p className="text-white/60 text-xs">Monitoreo Inteligente</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="p-4 space-y-2 relative z-10" aria-label="Navegación principal">
        {menuItems.map((item, index) => {
          const Icon = item.icon;
          const isActive = activeItem === item.id;

          return (
            <motion.button
              key={item.id}
              type="button"
              initial={{ opacity: 0, x: -16 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.06 }}
              onClick={() => onItemClick(item.id)}
              onKeyDown={(e) => handleKeyDown(e, item.id)}
              className={[
                "w-full flex items-center justify-between px-4 py-3 rounded-xl transition-all group relative overflow-hidden",
                "focus:outline-none focus-visible:ring-4 focus-visible:ring-[#3FA9F5]/20",
                isActive
                  ? "bg-gradient-to-r from-[#3FA9F5] to-[#3FA9F5]/80 text-white shadow-lg shadow-[#3FA9F5]/30"
                  : "text-white/70 hover:text-white hover:bg-white/5",
              ].join(" ")}
              aria-current={isActive ? "page" : undefined}
            >
              {/* hover background */}
              {!isActive && (
                <div className="absolute inset-0 bg-gradient-to-r from-[#3FA9F5]/0 to-[#3FA9F5]/10 opacity-0 group-hover:opacity-100 transition-opacity" />
              )}

              {/* active indicator */}
              {isActive && (
                <motion.div
                  layoutId="activeIndicator"
                  className="absolute left-0 top-0 bottom-0 w-1 bg-white rounded-r-full"
                  transition={{ type: "spring", stiffness: 300, damping: 30 }}
                />
              )}

              <div className="relative z-10 flex items-center gap-3 min-w-0">
                <div
                  className={[
                    "p-1.5 rounded-lg transition-all",
                    isActive ? "bg-white/20" : "bg-white/5 group-hover:bg-white/10",
                  ].join(" ")}
                >
                  <Icon className="w-5 h-5" />
                </div>

                <span className="text-sm font-medium truncate">{item.label}</span>
              </div>

              <ChevronRight
                className={[
                  "relative z-10 w-4 h-4 transition-all",
                  isActive ? "text-white/90" : "text-white/30 group-hover:text-white/60",
                  isActive ? "translate-x-0" : "group-hover:translate-x-0.5",
                ].join(" ")}
                aria-hidden="true"
              />
            </motion.button>
          );
        })}

        {isAdmin(currentUser) && (
          <div className="pt-3">
            <div className="mb-2 flex items-center gap-2 px-4 text-xs font-medium uppercase tracking-wide text-white/40">
              <ShieldCheck className="h-3.5 w-3.5" />
              Administracion
            </div>
            {adminItems.map((item, index) => {
              const Icon = item.icon;
              const isActive = activeItem === item.id || (item.id === "admin-users" && activeItem === "admin");

              return (
                <motion.button
                  key={item.id}
                  type="button"
                  initial={{ opacity: 0, x: -16 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: (menuItems.length + index) * 0.04 }}
                  onClick={() => onItemClick(item.id)}
                  onKeyDown={(e) => handleKeyDown(e, item.id)}
                  className={[
                    "w-full flex items-center justify-between px-4 py-3 rounded-xl transition-all group relative overflow-hidden",
                    "focus:outline-none focus-visible:ring-4 focus-visible:ring-[#3FA9F5]/20",
                    isActive ? "bg-white/15 text-white shadow-lg" : "text-white/70 hover:text-white hover:bg-white/5",
                  ].join(" ")}
                  aria-current={isActive ? "page" : undefined}
                >
                  {isActive && (
                    <motion.div
                      layoutId="activeAdminIndicator"
                      className="absolute left-0 top-0 bottom-0 w-1 bg-[#2ECC71] rounded-r-full"
                      transition={{ type: "spring", stiffness: 300, damping: 30 }}
                    />
                  )}

                  <div className="relative z-10 flex items-center gap-3 min-w-0">
                    <div className={["p-1.5 rounded-lg transition-all", isActive ? "bg-white/20" : "bg-white/5"].join(" ")}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <span className="text-sm font-medium truncate">{item.label}</span>
                  </div>

                  <ChevronRight className="relative z-10 w-4 h-4 text-white/40" aria-hidden="true" />
                </motion.button>
              );
            })}
          </div>
        )}
      </nav>

      {/* Footer */}
      <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-white/10 relative z-10">
        <div className="bg-white/5 backdrop-blur-sm rounded-xl p-3 border border-white/10">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs text-white/60">Estado del Sistema</span>
            <div className="flex items-center gap-2">
              <div className={`w-2 h-2 ${onlineDot} rounded-full ${systemOnline ? "animate-pulse" : ""}`} />
              <span className={`text-xs ${onlineTextColor}`}>{onlineText}</span>
            </div>
          </div>

          <div className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span className="text-white/50">Sensores activos</span>
              <span className="text-white/80">
                {sensorsActive}/{sensorsTotal}
              </span>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-white/50">Conexión IA</span>
              <span className="text-white/80">{aiText}</span>
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}
