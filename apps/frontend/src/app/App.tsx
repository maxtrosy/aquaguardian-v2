import { useCallback, useEffect, useState } from "react";
import { LoginScreen } from "./components/LoginScreen";
import { RegisterScreen } from "./components/RegisterScreen";
import { Sidebar } from "./components/Sidebar";
import { Header } from "./components/Header";
import { UserProfilePanel } from "./components/UserProfilePanel";
import { AlertsPanel } from "./components/AlertsPanel";
import { DashboardTab } from "./components/DashboardTab";
import { TrendsTab } from "./components/TrendsTab";
import { AlertsTab } from "./components/AlertsTab";
import { PondsManagerTab } from "./components/PondsManagerTab";
import { PondStatusTab } from "./components/PondStatusTab";
import { DevicesTab } from "./components/DevicesTab";
import { SettingsTab } from "./components/SettingsTab";
import { AccessDeniedMessage } from "./components/AccessDeniedMessage";
import { AdminAuditPage } from "./admin/AdminAuditPage";
import { AdminUserDetail } from "./admin/AdminUserDetail";
import { AdminUserForm } from "./admin/AdminUserForm";
import { AdminUsersPage } from "./admin/AdminUsersPage";
import { PasswordFlowScreen } from "./auth/PasswordFlows";

import { getEdgeDevices } from "../services/pondService";
import { clearAuth, getAuthUser, getMe, isAuthenticated, saveAuthUser, type AuthUser } from "../services/authService";
import { isAdmin } from "../utils/permissions";

const TAB_TITLES: Record<string, string> = {
  dashboard: "Dashboard",
  trends: "Tendencias",
  alerts: "Alertas",
  ponds: "Gestión de Estanques",
  "pond-status": "Estado del Estanque",
  "edge-devices": "Dispositivos",
  settings: "Configuración",
  "admin-users": "Administracion / Usuarios",
  "admin-audit": "Administracion / Auditoria",
};

function App() {
  const [currentScreen, setCurrentScreen] = useState<"login" | "register" | "dashboard">(
    isAuthenticated() ? "dashboard" : "login"
  );
  const [activeTab, setActiveTab] = useState("dashboard");
  const [sessionKey, setSessionKey] = useState(() => getAuthUser()?.id ?? "anonymous");
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(() => getAuthUser());
  const [route, setRoute] = useState(() => `${window.location.pathname}${window.location.search}`);
  const [isProfilePanelOpen, setIsProfilePanelOpen] = useState(false);
  const [isAlertsPanelOpen, setIsAlertsPanelOpen] = useState(false);
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false);
  const [selectedPond, setSelectedPond] = useState<string>("");
  const [systemOnline, setSystemOnline] = useState(false);
  const [sensorsActive, setSensorsActive] = useState(0);
  const [sensorsTotal, setSensorsTotal] = useState(0);

  const navigate = useCallback((path: string) => {
    window.history.pushState(null, "", path);
    setRoute(`${window.location.pathname}${window.location.search}`);
  }, []);

  const handleLogout = useCallback(() => {
    clearAuth();
    setIsProfilePanelOpen(false);
    setIsAlertsPanelOpen(false);
    setSelectedPond("");
    setSystemOnline(false);
    setSensorsActive(0);
    setSensorsTotal(0);
    setActiveTab("dashboard");
    setSessionKey("anonymous");
    setCurrentUser(null);
    setCurrentScreen("login");
    navigate("/");
  }, [navigate]);

  useEffect(() => {
    const handleExpired = () => handleLogout();
    window.addEventListener("aquaguardian:auth-expired", handleExpired);
    return () => window.removeEventListener("aquaguardian:auth-expired", handleExpired);
  }, [handleLogout]);

  useEffect(() => {
    const handlePopState = () => setRoute(`${window.location.pathname}${window.location.search}`);
    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  // Validate existing token with /auth/me on app startup
  useEffect(() => {
    if (!isAuthenticated()) return;
    getMe()
      .then((user) => {
        // Refresh stored user with latest data from backend
        const rememberMe = Boolean(localStorage.getItem("aq_user"));
        saveAuthUser(user, rememberMe);
        setSessionKey(user.id);
        setCurrentUser(user);
      })
      .catch(() => {
        // Token invalid or expired — auth interceptor handles 401 logout
      });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    let alive = true;

    if (currentScreen !== "dashboard") {
      setSystemOnline(false);
      setSensorsActive(0);
      setSensorsTotal(0);
      return;
    }

    const fetchSystem = async () => {
      try {
        const devices = await getEdgeDevices();
        if (!alive) return;

        setSensorsTotal(devices.length);
        setSensorsActive(devices.filter((d) => d.is_online).length);
        setSystemOnline(true);
      } catch {
        if (!alive) return;
        setSystemOnline(false);
        setSensorsTotal(0);
        setSensorsActive(0);
      }
    };

    fetchSystem();
    const id = window.setInterval(fetchSystem, 15000);

    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [currentScreen, sessionKey]);

  const handleLogin = () => {
    const user = getAuthUser();
    setCurrentUser(user);
    setSessionKey(user?.id ?? String(Date.now()));
    setSelectedPond("");
    setActiveTab("dashboard");
    setCurrentScreen("dashboard");
  };

  const handleRegister = () => setCurrentScreen("dashboard");
  const handleMenuItemClick = (itemId: string) => {
    setIsMobileNavOpen(false);
    if (itemId === "admin-users") {
      setActiveTab(itemId);
      navigate("/admin/users");
      return;
    }
    if (itemId === "admin-audit") {
      setActiveTab(itemId);
      navigate("/admin/audit");
      return;
    }
    setActiveTab(itemId);
    if (window.location.pathname !== "/") navigate("/");
  };
  const handlePondChange = useCallback((pondId: string) => setSelectedPond(pondId), []);

  useEffect(() => {
    document.body.style.overflow = isMobileNavOpen ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [isMobileNavOpen]);

  const path = route.split("?")[0] || "/";
  const isAdminRoute = path === "/admin" || path.startsWith("/admin/");
  const adminActiveTab = path.startsWith("/admin/audit") ? "admin-audit" : "admin-users";
  const effectiveActiveTab = isAdminRoute ? adminActiveTab : activeTab;

  const renderAdminRoute = () => {
    if (!isAdmin(currentUser)) {
      return <AccessDeniedMessage message="Necesitas rol de administrador para ver esta seccion." onBack={() => navigate("/")} />;
    }

    if (path === "/admin" || path === "/admin/users") {
      return <AdminUsersPage onNavigate={navigate} />;
    }
    if (path === "/admin/users/new") {
      return <AdminUserForm onNavigate={navigate} />;
    }
    const editMatch = path.match(/^\/admin\/users\/([^/]+)\/edit$/);
    if (editMatch) {
      return <AdminUserForm userId={decodeURIComponent(editMatch[1])} onNavigate={navigate} />;
    }
    const detailMatch = path.match(/^\/admin\/users\/([^/]+)$/);
    if (detailMatch) {
      return <AdminUserDetail userId={decodeURIComponent(detailMatch[1])} onNavigate={navigate} />;
    }
    if (path === "/admin/audit") {
      return <AdminAuditPage />;
    }
    return <AccessDeniedMessage message="La ruta de administracion no existe." onBack={() => navigate("/admin/users")} />;
  };

  const renderTabContent = () => {
    if (isAdminRoute) return renderAdminRoute();

    switch (activeTab) {
      case "dashboard":
        return <DashboardTab pondId={selectedPond} />;
      case "trends":
        return <TrendsTab pondId={selectedPond} />;
      case "alerts":
        return <AlertsTab pondId={selectedPond} />;
      case "ponds":
        return <PondsManagerTab />;
      case "pond-status":
        return <PondStatusTab pondId={selectedPond} />;
      case "edge-devices":
        return <DevicesTab />;
      case "settings":
        return <SettingsTab selectedPond={selectedPond} />;
      default:
        return <DashboardTab pondId={selectedPond} />;
    }
  };

  if (path === "/accept-invite") {
    return <PasswordFlowScreen kind="accept-invite" onNavigate={navigate} />;
  }

  if (path === "/forgot-password") {
    return <PasswordFlowScreen kind="forgot-password" onNavigate={navigate} />;
  }

  if (path === "/reset-password") {
    return <PasswordFlowScreen kind="reset-password" onNavigate={navigate} />;
  }

  if (path === "/change-password" && isAuthenticated()) {
    return <PasswordFlowScreen kind="change-password" onNavigate={navigate} />;
  }

  if (currentScreen === "login") {
    return <LoginScreen onLogin={handleLogin} onSwitchToRegister={() => setCurrentScreen("register")} onNavigate={navigate} />;
  }

  if (currentScreen === "register") {
    return <RegisterScreen onRegister={handleRegister} onSwitchToLogin={() => setCurrentScreen("login")} />;
  }

  const title = TAB_TITLES[effectiveActiveTab] ?? "Dashboard";

  return (
    <div className="min-h-screen overflow-x-hidden bg-[#F5F7FA]">
      <div className="hidden md:block">
        <Sidebar
          activeItem={effectiveActiveTab}
          onItemClick={handleMenuItemClick}
          systemOnline={systemOnline}
          sensorsActive={sensorsActive}
          sensorsTotal={sensorsTotal}
          aiStatus="OK"
          currentUser={currentUser}
        />
      </div>

      {isMobileNavOpen && (
        <div className="fixed inset-0 z-40 md:hidden" aria-modal="true" role="dialog">
          <button
            type="button"
            aria-label="Cerrar menu"
            className="absolute inset-0 bg-slate-950/60"
            onClick={() => setIsMobileNavOpen(false)}
          />
          <Sidebar
            activeItem={effectiveActiveTab}
            onItemClick={handleMenuItemClick}
            systemOnline={systemOnline}
            sensorsActive={sensorsActive}
            sensorsTotal={sensorsTotal}
            aiStatus="OK"
            currentUser={currentUser}
          />
        </div>
      )}

      <div className="min-w-0 md:ml-64">
        <Header
          selectedPond={selectedPond}
          onMenuClick={() => setIsMobileNavOpen(true)}
          onUserClick={() => setIsProfilePanelOpen(true)}
          onAlertsClick={() => setIsAlertsPanelOpen(true)}
          onPondChange={handlePondChange}
          onLogout={handleLogout}
          sessionKey={sessionKey}
        />

        <main className="px-4 pb-6 pt-36 sm:px-5 md:p-6 md:pt-20">
          <div className="mb-5 min-w-0 md:mb-6">
            <p className="text-xs text-gray-500">AquaGuardian / {title}</p>
            <h2 className="break-words text-xl font-semibold text-gray-900 md:text-2xl">{title}</h2>
          </div>

          <div className="min-w-0" key={`${sessionKey}-${activeTab}`}>{renderTabContent()}</div>

          <div className="mt-8 rounded-xl border border-gray-200 bg-white p-4 text-center">
            <p className="text-sm text-gray-600">
              <span className="font-semibold text-gray-900">AquaGuardian</span> - Intelligent Aquaculture Monitoring
              System
            </p>
            <p className="text-xs text-gray-500 mt-1">Powered by AI | Sistema Industrial de Monitoreo Predictivo</p>
          </div>
        </main>
      </div>

      <UserProfilePanel isOpen={isProfilePanelOpen} onClose={() => setIsProfilePanelOpen(false)} onLogout={handleLogout} />
      <AlertsPanel isOpen={isAlertsPanelOpen} onClose={() => setIsAlertsPanelOpen(false)} pondId={selectedPond} />
    </div>
  );
}

export default App;
