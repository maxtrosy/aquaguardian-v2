import { useState, useEffect, useCallback } from "react";
import { LoginScreen } from "./components/LoginScreen";
import { RegisterScreen } from "./components/RegisterScreen";
import { Sidebar } from "./components/Sidebar";
import { Header } from "./components/Header";
import { UserProfilePanel } from "./components/UserProfilePanel";
import { AlertsPanel } from "./components/AlertsPanel";
import { DashboardTab } from "./components/DashboardTab";
import { TrendsTab } from "./components/TrendsTab";
import { AlertsTab } from "./components/AlertsTab";
import { PondStatusTab } from "./components/PondStatusTab";
import { DevicesTab } from "./components/DevicesTab";
import { SettingsTab } from "./components/SettingsTab";

// ✅ Backend: sensores/estado (GET /edge/devices)
import { getEdgeDevices } from "../services/pondService";
import { clearAuth, isAuthenticated } from "../services/authService";

function App() {
  const [currentScreen, setCurrentScreen] = useState<"login" | "register" | "dashboard">(
    isAuthenticated() ? "dashboard" : "login"
  );
  const [activeTab, setActiveTab] = useState("dashboard");

  const [isProfilePanelOpen, setIsProfilePanelOpen] = useState(false);
  const [isAlertsPanelOpen, setIsAlertsPanelOpen] = useState(false);

  // ✅ fuente de verdad del estanque seleccionado
  const [selectedPond, setSelectedPond] = useState<string>("");

  // ✅ Conectado al backend (Sidebar footer)
  const [systemOnline, setSystemOnline] = useState(false);
  const [sensorsActive, setSensorsActive] = useState(0);
  const [sensorsTotal, setSensorsTotal] = useState(0);

  // (Opcional: si no lo usas, borra timestamp + este effect)
  const [timestamp, setTimestamp] = useState("—");
  useEffect(() => {
    const interval = setInterval(() => {
      const now = new Date();
      const formatted = now
        .toLocaleString("es-ES", {
          year: "numeric",
          month: "2-digit",
          day: "2-digit",
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: false,
        })
        .replace(/\//g, "-")
        .replace(",", "");
      setTimestamp(formatted);
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  // ✅ Poll de estado del sistema y sensores (solo en dashboard)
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

        const total = devices.length;
        const active = devices.filter((d) => d.is_online).length;

        setSensorsTotal(total);
        setSensorsActive(active);

        // "Online" = backend responde (aunque no haya devices)
        setSystemOnline(true);
      } catch {
        if (!alive) return;
        setSystemOnline(false);
        setSensorsTotal(0);
        setSensorsActive(0);
      }
    };

    fetchSystem();
    const id = window.setInterval(fetchSystem, 15000); // cada 15s

    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [currentScreen]);

  const handleLogin = () => {
    setSelectedPond("");
    setActiveTab("dashboard");
    setCurrentScreen("dashboard");
  };
  const handleRegister = () => setCurrentScreen("dashboard");
  const handleMenuItemClick = (itemId: string) => setActiveTab(itemId);

  const handleLogout = () => {
    clearAuth();
    setIsProfilePanelOpen(false);
    setIsAlertsPanelOpen(false);
    setSelectedPond("");
    setSystemOnline(false);
    setSensorsActive(0);
    setSensorsTotal(0);
    setActiveTab("dashboard");
    setCurrentScreen("login");
  };

  const handlePondChange = useCallback((pondId: string) => {
    setSelectedPond(pondId);
  }, []);

  const renderTabContent = () => {
    switch (activeTab) {
      case "dashboard":
        return <DashboardTab pondId={selectedPond} />;
      case "trends":
        return <TrendsTab pondId={selectedPond} />;
      case "alerts":
        return <AlertsTab pondId={selectedPond} />;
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
        />

        <main className="pt-20 p-6">
          {renderTabContent()}

          <div className="mt-8 p-4 bg-white rounded-xl border border-gray-200 text-center">
            <p className="text-sm text-gray-600">
              <span className="font-semibold text-gray-900">AquaGuardian</span> – Intelligent Aquaculture Monitoring
              System
            </p>
            <p className="text-xs text-gray-500 mt-1">Powered by AI | Sistema Industrial de Monitoreo Predictivo</p>
          </div>

          {/* <div className="text-xs text-gray-400 mt-2">Clock: {timestamp}</div> */}
        </main>
      </div>

      <UserProfilePanel
        isOpen={isProfilePanelOpen}
        onClose={() => setIsProfilePanelOpen(false)}
        onLogout={handleLogout}
      />

      <AlertsPanel isOpen={isAlertsPanelOpen} onClose={() => setIsAlertsPanelOpen(false)} pondId={selectedPond} />
    </div>
  );
}

export default App;
