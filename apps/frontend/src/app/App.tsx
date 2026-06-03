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

import { getEdgeDevices } from "../services/pondService";
import { clearAuth, getAuthUser, getMe, isAuthenticated, saveAuthUser } from "../services/authService";

const TAB_TITLES: Record<string, string> = {
  dashboard: "Dashboard",
  trends: "Tendencias",
  alerts: "Alertas",
  ponds: "Gestión de Estanques",
  "pond-status": "Estado del Estanque",
  "edge-devices": "Dispositivos",
  settings: "Configuración",
};

function App() {
  const [currentScreen, setCurrentScreen] = useState<"login" | "register" | "dashboard">(
    isAuthenticated() ? "dashboard" : "login"
  );
  const [activeTab, setActiveTab] = useState("dashboard");
  const [sessionKey, setSessionKey] = useState(() => getAuthUser()?.id ?? "anonymous");
  const [isProfilePanelOpen, setIsProfilePanelOpen] = useState(false);
  const [isAlertsPanelOpen, setIsAlertsPanelOpen] = useState(false);
  const [selectedPond, setSelectedPond] = useState<string>("");
  const [systemOnline, setSystemOnline] = useState(false);
  const [sensorsActive, setSensorsActive] = useState(0);
  const [sensorsTotal, setSensorsTotal] = useState(0);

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
    setCurrentScreen("login");
  }, []);

  useEffect(() => {
    const handleExpired = () => handleLogout();
    window.addEventListener("aquaguardian:auth-expired", handleExpired);
    return () => window.removeEventListener("aquaguardian:auth-expired", handleExpired);
  }, [handleLogout]);

  // Validate existing token with /auth/me on app startup
  useEffect(() => {
    if (!isAuthenticated()) return;
    getMe()
      .then((user) => {
        // Refresh stored user with latest data from backend
        const rememberMe = Boolean(localStorage.getItem("aq_user"));
        saveAuthUser(user, rememberMe);
        setSessionKey(user.id);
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
    setSessionKey(getAuthUser()?.id ?? String(Date.now()));
    setSelectedPond("");
    setActiveTab("dashboard");
    setCurrentScreen("dashboard");
  };

  const handleRegister = () => setCurrentScreen("dashboard");
  const handleMenuItemClick = (itemId: string) => setActiveTab(itemId);
  const handlePondChange = useCallback((pondId: string) => setSelectedPond(pondId), []);

  const renderTabContent = () => {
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

  if (currentScreen === "login") {
    return <LoginScreen onLogin={handleLogin} onSwitchToRegister={() => setCurrentScreen("register")} />;
  }

  if (currentScreen === "register") {
    return <RegisterScreen onRegister={handleRegister} onSwitchToLogin={() => setCurrentScreen("login")} />;
  }

  const title = TAB_TITLES[activeTab] ?? "Dashboard";

  return (
    <div className="min-h-screen bg-[#F5F7FA]">
      <Sidebar
        activeItem={activeTab}
        onItemClick={handleMenuItemClick}
        systemOnline={systemOnline}
        sensorsActive={sensorsActive}
        sensorsTotal={sensorsTotal}
        aiStatus="OK"
      />

      <div className="ml-64">
        <Header
          selectedPond={selectedPond}
          onUserClick={() => setIsProfilePanelOpen(true)}
          onAlertsClick={() => setIsAlertsPanelOpen(true)}
          onPondChange={handlePondChange}
          onLogout={handleLogout}
          sessionKey={sessionKey}
        />

        <main className="pt-20 p-6">
          <div className="mb-6">
            <p className="text-xs text-gray-500">AquaGuardian / {title}</p>
            <h2 className="text-2xl font-semibold text-gray-900">{title}</h2>
          </div>

          <div key={`${sessionKey}-${activeTab}`}>{renderTabContent()}</div>

          <div className="mt-8 p-4 bg-white rounded-xl border border-gray-200 text-center">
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
