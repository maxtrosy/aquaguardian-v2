// src/app/components/SettingsTab.tsx
import { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import {
  Save,
  Download,
  RotateCcw,
  Bell,
  Cpu,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";
import {
  getPonds,
  getGlobalSettings,
  updateGlobalSettings,
  getEffectivePondSettings,
  updatePondOverride,
  type PondInfo,
  type SettingsPayload,
  type SettingsResponse,
  type ThresholdsConfig,
  type AIConfig,
  type NotificationConfig,
} from "../../services/pondService";

// ✅ Defaults (si el backend no tiene settings aún)
const DEFAULT_THRESHOLDS: ThresholdsConfig = {
  phMin: 6.5,
  phMax: 8.5,
  tempMin: 20,
  tempMax: 32,
  turbidityMax: 50,
  oxygenMin: 4,
};

const DEFAULT_AI: AIConfig = { inferenceFrequency: 15 };

const DEFAULT_NOTIFICATIONS: NotificationConfig = {
  autoAlerts: true,
  emailNotifications: false,
};

const GLOBAL_SCOPE = ""; // "" = configuración general/global

function clamp(n: number, min: number, max: number) {
  return Math.max(min, Math.min(max, n));
}

/**
 * Configuración híbrida:
 *  - Scope "general": edita los defaults globales (GET/PUT /settings).
 *  - Scope por pond: edita el override del pond (GET/PUT /settings/ponds/{id}),
 *    mostrando la configuración efectiva (global + override).
 *
 * El prop `selectedPond` (del Header) solo se usa como scope inicial sugerido.
 */
type SettingsTabProps = {
  selectedPond?: string;
};

export function SettingsTab({ selectedPond }: SettingsTabProps) {
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [scope, setScope] = useState<string>(selectedPond?.trim() || GLOBAL_SCOPE);

  const [thresholds, setThresholds] = useState<ThresholdsConfig>(DEFAULT_THRESHOLDS);
  const [aiConfig, setAiConfig] = useState<AIConfig>(DEFAULT_AI);
  const [notifications, setNotifications] = useState<NotificationConfig>(DEFAULT_NOTIFICATIONS);

  const [isSaving, setIsSaving] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const [toast, setToast] = useState<
    | { type: "success"; text: string }
    | { type: "error"; text: string }
    | null
  >(null);

  const scopeLabel = useMemo(
    () => (scope === GLOBAL_SCOPE ? "Configuración general" : `Configuración de pond: ${scope}`),
    [scope]
  );

  const showToast = (t: NonNullable<typeof toast>) => {
    setToast(t);
    window.setTimeout(() => setToast(null), 2500);
  };

  // Aplica una respuesta del backend (global o effective) al estado del formulario.
  const applySettings = (s: SettingsResponse) => {
    setThresholds({
      phMin: clamp(Number(s.thresholds?.phMin ?? DEFAULT_THRESHOLDS.phMin), 5, 7),
      phMax: clamp(Number(s.thresholds?.phMax ?? DEFAULT_THRESHOLDS.phMax), 7, 9),
      tempMin: clamp(Number(s.thresholds?.tempMin ?? DEFAULT_THRESHOLDS.tempMin), 18, 25),
      tempMax: clamp(Number(s.thresholds?.tempMax ?? DEFAULT_THRESHOLDS.tempMax), 25, 32),
      turbidityMax: clamp(Number(s.thresholds?.turbidityMax ?? DEFAULT_THRESHOLDS.turbidityMax), 10, 100),
      oxygenMin: clamp(Number(s.thresholds?.oxygenMin ?? DEFAULT_THRESHOLDS.oxygenMin), 2, 8),
    });
    setAiConfig({
      inferenceFrequency: clamp(Number(s.aiConfig?.inferenceFrequency ?? DEFAULT_AI.inferenceFrequency), 1, 30),
    });
    setNotifications({
      autoAlerts: Boolean(s.notifications?.autoAlerts ?? DEFAULT_NOTIFICATIONS.autoAlerts),
      emailNotifications: Boolean(s.notifications?.emailNotifications ?? DEFAULT_NOTIFICATIONS.emailNotifications),
    });
  };

  // Cargar estanques accesibles (para el selector de scope).
  useEffect(() => {
    let alive = true;
    getPonds()
      .then((rows) => {
        if (alive) setPonds(rows);
      })
      .catch(() => {
        /* el selector queda solo con "General" */
      });
    return () => {
      alive = false;
    };
  }, []);

  // Cargar settings según el scope (general o pond).
  useEffect(() => {
    let alive = true;

    async function load() {
      setIsLoading(true);
      try {
        if (scope === GLOBAL_SCOPE) {
          const s = await getGlobalSettings();
          if (!alive) return;
          applySettings(s);
        } else {
          const res = await getEffectivePondSettings(scope);
          if (!alive) return;
          applySettings(res.effective);
        }
      } catch {
        if (!alive) return;
        setThresholds(DEFAULT_THRESHOLDS);
        setAiConfig(DEFAULT_AI);
        setNotifications(DEFAULT_NOTIFICATIONS);
        showToast({
          type: "error",
          text: `No pude cargar la configuración (${scopeLabel.toLowerCase()}). Usando valores por defecto.`,
        });
      } finally {
        if (alive) setIsLoading(false);
      }
    }

    load();
    return () => {
      alive = false;
    };
  }, [scope]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSave = async () => {
    const payload: SettingsPayload = { thresholds, aiConfig, notifications };

    setIsSaving(true);
    try {
      if (scope === GLOBAL_SCOPE) {
        await updateGlobalSettings(payload);
      } else {
        await updatePondOverride(scope, payload);
      }
      showToast({ type: "success", text: "Configuración guardada correctamente." });
    } catch (e: any) {
      const detail = e?.response?.data?.detail;
      showToast({
        type: "error",
        text: typeof detail === "string" ? detail : "Error guardando la configuración.",
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleExport = () => {
    const config = { scope: scope || "global", thresholds, aiConfig, notifications };
    const blob = new Blob([JSON.stringify(config, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aquaguardian-config-${scope || "global"}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleReset = () => {
    if (confirm("¿Restaurar valores predeterminados? Esta acción no se puede deshacer.")) {
      setThresholds(DEFAULT_THRESHOLDS);
      setAiConfig(DEFAULT_AI);
      setNotifications(DEFAULT_NOTIFICATIONS);
      showToast({ type: "success", text: "Valores restaurados (no guardados aún)." });
    }
  };

  return (
    <div className="w-full max-w-4xl space-y-5 md:space-y-6">
      {/* Scope selector */}
      <div className="flex flex-col gap-3 rounded-xl border border-gray-200 bg-white p-4 shadow-lg sm:flex-row sm:flex-wrap sm:items-center">
        <label className="text-sm text-gray-700">Ámbito de configuración:</label>
        <select
          aria-label="Ámbito de configuración"
          value={scope}
          onChange={(e) => setScope(e.target.value)}
          className="w-full rounded-lg border border-gray-200 bg-gray-100 px-3 py-2 text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-[#3FA9F5]/30 sm:w-auto"
        >
          <option value={GLOBAL_SCOPE}>Configuración general</option>
          {ponds.map((p) => (
            <option key={p.pond_id} value={p.pond_id}>
              {p.name || p.pond_id}
            </option>
          ))}
        </select>
        <span className="text-xs text-gray-500 sm:ml-auto">{scopeLabel}</span>
      </div>

      {/* Toast */}
      {toast && (
        <div
          className={`rounded-xl border p-3 flex items-center gap-2 ${
            toast.type === "success"
              ? "bg-green-50 border-green-200 text-green-800"
              : "bg-red-50 border-red-200 text-red-800"
          }`}
        >
          {toast.type === "success" ? (
            <CheckCircle2 className="w-4 h-4" />
          ) : (
            <AlertTriangle className="w-4 h-4" />
          )}
          <span className="text-sm">{toast.text}</span>
        </div>
      )}

      {/* Loading */}
      {isLoading && (
        <div className="bg-white rounded-xl p-6 shadow-lg border border-gray-200">
          <div className="flex items-center gap-3">
            <div className="w-5 h-5 border-2 border-gray-300 border-t-gray-700 rounded-full animate-spin" />
            <p className="text-sm text-gray-600">
              Cargando configuración (<b>{scopeLabel}</b>)…
            </p>
          </div>
        </div>
      )}

      {/* Alert Thresholds */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white rounded-xl p-6 shadow-lg border border-gray-200"
      >
        <h3 className="text-lg text-gray-900 mb-6 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full" />
          Umbrales de Alerta <span className="text-xs text-gray-500">({scopeLabel})</span>
        </h3>

        <div className="space-y-6">
          {/* pH Range */}
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <div>
              <label className="block text-sm text-gray-700 mb-3">pH Mínimo</label>
              <div className="space-y-2">
                <input
                  type="range"
                  min="5"
                  max="7"
                  step="0.1"
                  value={thresholds.phMin}
                  onChange={(e) =>
                    setThresholds({ ...thresholds, phMin: parseFloat(e.target.value) })
                  }
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#3FA9F5]"
                />
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">5.0</span>
                  <span className="text-sm text-gray-900 font-semibold">
                    {thresholds.phMin.toFixed(1)}
                  </span>
                  <span className="text-xs text-gray-500">7.0</span>
                </div>
              </div>
            </div>

            <div>
              <label className="block text-sm text-gray-700 mb-3">pH Máximo</label>
              <div className="space-y-2">
                <input
                  type="range"
                  min="7"
                  max="9"
                  step="0.1"
                  value={thresholds.phMax}
                  data-testid="ph-max"
                  onChange={(e) =>
                    setThresholds({ ...thresholds, phMax: parseFloat(e.target.value) })
                  }
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#3FA9F5]"
                />
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">7.0</span>
                  <span className="text-sm text-gray-900 font-semibold" data-testid="ph-max-value">
                    {thresholds.phMax.toFixed(1)}
                  </span>
                  <span className="text-xs text-gray-500">9.0</span>
                </div>
              </div>
            </div>
          </div>

          {/* Temperature Range */}
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <div>
              <label className="block text-sm text-gray-700 mb-3">
                Temperatura Mínima (°C)
              </label>
              <div className="space-y-2">
                <input
                  type="range"
                  min="18"
                  max="25"
                  step="0.5"
                  value={thresholds.tempMin}
                  onChange={(e) =>
                    setThresholds({ ...thresholds, tempMin: parseFloat(e.target.value) })
                  }
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#F1C40F]"
                />
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">18°C</span>
                  <span className="text-sm text-gray-900 font-semibold">
                    {thresholds.tempMin.toFixed(1)}°C
                  </span>
                  <span className="text-xs text-gray-500">25°C</span>
                </div>
              </div>
            </div>

            <div>
              <label className="block text-sm text-gray-700 mb-3">
                Temperatura Máxima (°C)
              </label>
              <div className="space-y-2">
                <input
                  type="range"
                  min="25"
                  max="32"
                  step="0.5"
                  value={thresholds.tempMax}
                  onChange={(e) =>
                    setThresholds({ ...thresholds, tempMax: parseFloat(e.target.value) })
                  }
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#F1C40F]"
                />
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">25°C</span>
                  <span className="text-sm text-gray-900 font-semibold">
                    {thresholds.tempMax.toFixed(1)}°C
                  </span>
                  <span className="text-xs text-gray-500">32°C</span>
                </div>
              </div>
            </div>
          </div>

          {/* Turbidity Max */}
          <div>
            <label className="block text-sm text-gray-700 mb-3">
              Turbidez Máxima (NTU)
            </label>
            <div className="space-y-2">
              <input
                type="range"
                min="10"
                max="100"
                step="5"
                value={thresholds.turbidityMax}
                onChange={(e) =>
                  setThresholds({
                    ...thresholds,
                    turbidityMax: parseFloat(e.target.value),
                  })
                }
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#E74C3C]"
              />
              <div className="flex items-center justify-between">
                <span className="text-xs text-gray-500">10 NTU</span>
                <span className="text-sm text-gray-900 font-semibold">
                  {thresholds.turbidityMax} NTU
                </span>
                <span className="text-xs text-gray-500">100 NTU</span>
              </div>
            </div>
          </div>

          {/* Oxygen Min */}
          <div>
            <label className="block text-sm text-gray-700 mb-3">
              Oxígeno Disuelto Mínimo (mg/L)
            </label>
            <div className="space-y-2">
              <input
                type="range"
                min="2"
                max="8"
                step="0.5"
                value={thresholds.oxygenMin}
                onChange={(e) =>
                  setThresholds({
                    ...thresholds,
                    oxygenMin: parseFloat(e.target.value),
                  })
                }
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#2ECC71]"
              />
              <div className="flex items-center justify-between">
                <span className="text-xs text-gray-500">2.0 mg/L</span>
                <span className="text-sm text-gray-900 font-semibold">
                  {thresholds.oxygenMin.toFixed(1)} mg/L
                </span>
                <span className="text-xs text-gray-500">8.0 mg/L</span>
              </div>
            </div>
          </div>
        </div>

        <p className="text-xs text-gray-500 mt-6 p-3 bg-blue-50 border border-blue-100 rounded-lg">
          Los umbrales configurados arriba se usan para clasificar mediciones,
          generar alertas y calcular el riesgo del estanque.
        </p>
      </motion.div>

      {/* AI Configuration */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-white rounded-xl p-6 shadow-lg border border-gray-200"
      >
        <h3 className="text-lg text-gray-900 mb-6 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full" />
          <Cpu className="w-5 h-5 text-[#3FA9F5]" />
          Configuración de Análisis
        </h3>

        <div className="space-y-4">
          <div>
            <label className="block text-sm text-gray-700 mb-3">
              Frecuencia recomendada de monitoreo
            </label>
            <div className="space-y-2">
              <input
                type="range"
                min="1"
                max="30"
                step="1"
                value={aiConfig.inferenceFrequency}
                onChange={(e) =>
                  setAiConfig({
                    ...aiConfig,
                    inferenceFrequency: parseInt(e.target.value, 10),
                  })
                }
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#3FA9F5]"
              />
              <div className="flex items-center justify-between">
                <span className="text-xs text-gray-500">1 min</span>
                <span className="text-sm text-gray-900 font-semibold">
                  Cada {aiConfig.inferenceFrequency} minutos
                </span>
                <span className="text-xs text-gray-500">30 min</span>
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-2">
              Define cada cuánto se recomienda enviar mediciones para este estanque.
              El análisis de riesgo se ejecuta automáticamente cuando llega una nueva
              medición (no en un intervalo fijo).
            </p>
          </div>
        </div>
      </motion.div>

      {/* Notifications */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="bg-white rounded-xl p-6 shadow-lg border border-gray-200"
      >
        <h3 className="text-lg text-gray-900 mb-6 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full" />
          <Bell className="w-5 h-5 text-[#3FA9F5]" />
          Notificaciones
        </h3>

        <div className="space-y-4">
          <div className="flex flex-col gap-3 rounded-lg bg-gray-50 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm text-gray-900">Activar alertas automáticas</p>
              <p className="text-xs text-gray-500 mt-1">
                Recibir notificaciones cuando se detecten anomalías
              </p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={notifications.autoAlerts}
                onChange={(e) =>
                  setNotifications({ ...notifications, autoAlerts: e.target.checked })
                }
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-300 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-[#3FA9F5]/20 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#3FA9F5]" />
            </label>
          </div>

          <div className="flex flex-col gap-3 rounded-lg bg-gray-50 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm text-gray-900">Notificaciones por email</p>
              <p className="text-xs text-gray-500 mt-1">
                Enviar reportes y alertas críticas por correo electrónico
              </p>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={notifications.emailNotifications}
                onChange={(e) =>
                  setNotifications({
                    ...notifications,
                    emailNotifications: e.target.checked,
                  })
                }
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-gray-300 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-[#3FA9F5]/20 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#3FA9F5]" />
            </label>
          </div>
        </div>
      </motion.div>

      {/* Action Buttons */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        className="flex flex-col gap-3 sm:flex-row sm:gap-4"
      >
        <button
          onClick={handleSave}
          disabled={isSaving}
          data-testid="save-settings"
          className="flex w-full flex-1 items-center justify-center gap-2 rounded-lg bg-[#3FA9F5] px-6 py-3 text-white shadow-lg transition-all hover:bg-[#3FA9F5]/90 hover:shadow-xl disabled:opacity-50"
        >
          {isSaving ? (
            <>
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Guardando...
            </>
          ) : (
            <>
              <Save className="w-5 h-5" />
              Guardar Cambios
            </>
          )}
        </button>

        <button
          onClick={handleExport}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#2ECC71] px-6 py-3 text-white shadow-lg transition-all hover:bg-[#27AE60] hover:shadow-xl sm:w-auto"
        >
          <Download className="w-5 h-5" />
          Exportar Configuración
        </button>

        <button
          onClick={handleReset}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-gray-600 px-6 py-3 text-white shadow-lg transition-all hover:bg-gray-700 hover:shadow-xl sm:w-auto"
        >
          <RotateCcw className="w-5 h-5" />
          Restaurar
        </button>
      </motion.div>
    </div>
  );
}
