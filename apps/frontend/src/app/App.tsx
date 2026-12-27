import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import { LoginScreen } from "./components/LoginScreen";
import { Sidebar } from "./components/Sidebar";
import { Header } from "./components/Header";
import { UserProfilePanel } from "./components/UserProfilePanel";
import { AlertsPanel } from "./components/AlertsPanel";
import { AccessDeniedMessage } from "./components/AccessDeniedMessage";
import { Panel, Sheet, Skeleton } from "./components/kit";

import { getEdgeDevices } from "../services/pondService";
import { clearAuth, getAuthUser, getMe, isAuthenticated, saveAuthUser, type AuthUser } from "../services/authService";
import { isAdmin } from "../utils/permissions";
import { refreshWhileVisible } from "../utils/polling";

// Cada pantalla se descarga cuando se abre: para iniciar sesion no hacen falta las graficas.
const RegisterScreen = lazy(() => import("./components/RegisterScreen").then((m) => ({ default: m.RegisterScreen })));
const DashboardTab = lazy(() => import("./components/DashboardTab").then((m) => ({ default: m.DashboardTab })));
const TrendsTab = lazy(() => import("./components/TrendsTab").then((m) => ({ default: m.TrendsTab })));
const AlertsTab = lazy(() => import("./components/AlertsTab").then((m) => ({ default: m.AlertsTab })));
const PondsManagerTab = lazy(() => import("./components/PondsManagerTab").then((m) => ({ default: m.PondsManagerTab })));
const PondStatusTab = lazy(() => import("./components/PondStatusTab").then((m) => ({ default: m.PondStatusTab })));
const DevicesTab = lazy(() => import("./components/DevicesTab").then((m) => ({ default: m.DevicesTab })));
const SettingsTab = lazy(() => import("./components/SettingsTab").then((m) => ({ default: m.SettingsTab })));
const AdminAuditPage = lazy(() => import("./admin/AdminAuditPage").then((m) => ({ default: m.AdminAuditPage })));
const AdminUserDetail = lazy(() => import("./admin/AdminUserDetail").then((m) => ({ default: m.AdminUserDetail })));
const AdminUserForm = lazy(() => import("./admin/AdminUserForm").then((m) => ({ default: m.AdminUserForm })));
const AdminUsersPage = lazy(() => import("./admin/AdminUsersPage").then((m) => ({ default: m.AdminUsersPage })));
const PasswordFlowScreen = lazy(() => import("./auth/PasswordFlows").then((m) => ({ default: m.PasswordFlowScreen })));

const TAB_TITLES: Record<string, string> = {
  dashboard: "Dashboard",
  trends: "Tendencias",
  alerts: "Alertas",
  ponds: "Gestión de estanques",
  "pond-status": "Estado del estanque",
  "edge-devices": "Dispositivos",
  settings: "Configuración",
  "admin-users": "Usuarios",
  "admin-audit": "Auditoría",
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
  const [systemOnline, setSystemOnline] = useState<boolean | null>(null); // null = aún sin respuesta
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
    setSystemOnline(null);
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
      setSystemOnline(null);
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
    const stop = refreshWhileVisible(fetchSystem);

    return () => {
      alive = false;
      stop();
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

  const path = route.split("?")[0] || "/";
  const isAdminRoute = path === "/admin" || path.startsWith("/admin/");
  const adminActiveTab = path.startsWith("/admin/audit") ? "admin-audit" : "admin-users";
  const effectiveActiveTab = isAdminRoute ? adminActiveTab : activeTab;

  const renderAdminRoute = () => {
    if (!isAdmin(currentUser)) {
      return <AccessDeniedMessage message="Necesitas rol de administrador para ver esta sección." onBack={() => navigate("/")} />;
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
    return <AccessDeniedMessage message="Esta página de administración no existe." onBack={() => navigate("/admin/users")} />;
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
    return <Suspense fallback={null}><PasswordFlowScreen kind="accept-invite" onNavigate={navigate} /></Suspense>;
  }

  if (path === "/forgot-password") {
    return <Suspense fallback={null}><PasswordFlowScreen kind="forgot-password" onNavigate={navigate} /></Suspense>;
  }

  if (path === "/reset-password") {
    return <Suspense fallback={null}><PasswordFlowScreen kind="reset-password" onNavigate={navigate} /></Suspense>;
  }

  if (path === "/change-password" && isAuthenticated()) {
    return <Suspense fallback={null}><PasswordFlowScreen kind="change-password" onNavigate={navigate} /></Suspense>;
  }

  if (currentScreen === "login") {
    return <LoginScreen onLogin={handleLogin} onSwitchToRegister={() => setCurrentScreen("register")} onNavigate={navigate} />;
  }

  if (currentScreen === "register") {
    return (
      <Suspense fallback={null}>
        <RegisterScreen onRegister={handleLogin} onSwitchToLogin={() => setCurrentScreen("login")} />
      </Suspense>
    );
  }

  const title = TAB_TITLES[effectiveActiveTab] ?? "Dashboard";

  const sidebar = (
    <Sidebar
      activeItem={effectiveActiveTab}
      onItemClick={handleMenuItemClick}
      systemOnline={systemOnline}
      sensorsActive={sensorsActive}
      sensorsTotal={sensorsTotal}
      currentUser={currentUser}
    />
  );

  return (
    <div className="min-h-screen bg-ground">
      <aside className="fixed inset-y-0 left-0 hidden w-60 overflow-y-auto border-r border-line md:block">{sidebar}</aside>

      <Sheet open={isMobileNavOpen} onClose={() => setIsMobileNavOpen(false)} label="Menú" side="left">
        {sidebar}
      </Sheet>

      <div className="min-w-0 md:ml-60">
        <Header
          selectedPond={selectedPond}
          onMenuClick={() => setIsMobileNavOpen(true)}
          onUserClick={() => setIsProfilePanelOpen(true)}
          onAlertsClick={() => setIsAlertsPanelOpen(true)}
          onPondChange={handlePondChange}
          onLogout={handleLogout}
          sessionKey={sessionKey}
        />

        <main className="mx-auto max-w-7xl px-4 pb-12 pt-5 md:px-6">
          <h2 className="mb-4 break-words text-xl text-ink md:text-2xl">{title}</h2>
          <div className="min-w-0" key={`${sessionKey}-${activeTab}`}>
            <Suspense
              fallback={
                <Panel flush>
                  <Skeleton label={`Abriendo ${title}`} rows={5} />
                </Panel>
              }
            >
              {renderTabContent()}
            </Suspense>
          </div>
        </main>
      </div>

      <UserProfilePanel
        isOpen={isProfilePanelOpen}
        onClose={() => setIsProfilePanelOpen(false)}
        onLogout={handleLogout}
        onNavigate={navigate}
      />
      <AlertsPanel isOpen={isAlertsPanelOpen} onClose={() => setIsAlertsPanelOpen(false)} pondId={selectedPond} />
    </div>
  );
}

export default App;
