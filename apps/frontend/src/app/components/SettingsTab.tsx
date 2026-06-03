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
  getPondSettings,
  savePondSettings,
  type SettingsPayload,
  type ThresholdsConfig,
  type AIConfig,
  type NotificationConfig,
} from "../../services/pondService";

// ✅ Defaults (si el backend no tiene settings aún)
const DEFAULT_THRESHOLDS: ThresholdsConfig = {
  phMin: 6.5,
  phMax: 7.5,
  tempMin: 24,
  tempMax: 26,
  turbidityMax: 35,
  oxygenMin: 4.5,
};

const DEFAULT_AI: AIConfig = { inferenceFrequency: 5 };

const DEFAULT_NOTIFICATIONS: NotificationConfig = {
  autoAlerts: true,
  emailNotifications: true,
};

function clamp(n: number, min: number, max: number) {
  return Math.max(min, Math.min(max, n));
}

function safePondId(v: unknown): string {
  return typeof v === "string" ? v.trim() : "";
}

/**
 * ✅ IMPORTANTE:
 * Este componente DEBE recibir el pond seleccionado desde el Header (estado en App.tsx).
 * Ejemplo:
 *   <SettingsTab selectedPond={selectedPond} />
 */
type SettingsTabProps = {
  selectedPond: string;
};

export function SettingsTab({ selectedPond }: SettingsTabProps) {
  const pondId = useMemo(() => safePondId(selectedPond), [selectedPond]);

  const [thresholds, setThresholds] =
    useState<ThresholdsConfig>(DEFAULT_THRESHOLDS);
  const [aiConfig, setAiConfig] = useState<AIConfig>(DEFAULT_AI);
  const [notifications, setNotifications] =
    useState<NotificationConfig>(DEFAULT_NOTIFICATIONS);

  const [isSaving, setIsSaving] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const [toast, setToast] = useState<
    | { type: "success"; text: string }
    | { type: "error"; text: string }
    | null
  >(null);

  const showToast = (t: NonNullable<typeof toast>) => {
    setToast(t);
    window.setTimeout(() => setToast(null), 2500);
  };

  // ✅ Cargar settings desde backend (GET /settings/{pond_id})
  useEffect(() => {
    let alive = true;

    async function load() {
      if (!pondId) {
        setIsLoading(false);
        return;
      }

      setIsLoading(true);

      try {
        const s = await getPondSettings(pondId);
        if (!alive) return;

        setThresholds({
          phMin: clamp(
            Number(s.thresholds?.phMin ?? DEFAULT_THRESHOLDS.phMin),
            5,
            7
          ),
          phMax: clamp(
            Number(s.thresholds?.phMax ?? DEFAULT_THRESHOLDS.phMax),
            7,
            9
          ),
          tempMin: clamp(
            Number(s.thresholds?.tempMin ?? DEFAULT_THRESHOLDS.tempMin),
            18,
            25
          ),
          tempMax: clamp(
            Number(s.thresholds?.tempMax ?? DEFAULT_THRESHOLDS.tempMax),
            25,
            32
          ),
          turbidityMax: clamp(
            Number(s.thresholds?.turbidityMax ?? DEFAULT_THRESHOLDS.turbidityMax),
            10,
            100
          ),
          oxygenMin: clamp(
            Number(s.thresholds?.oxygenMin ?? DEFAULT_THRESHOLDS.oxygenMin),
            2,
            8
          ),
        });

        setAiConfig({
          inferenceFrequency: clamp(
            Number(s.aiConfig?.inferenceFrequency ?? DEFAULT_AI.inferenceFrequency),
            1,
            30
          ),
        });

        setNotifications({
          autoAlerts: Boolean(
            s.notifications?.autoAlerts ?? DEFAULT_NOTIFICATIONS.autoAlerts
          ),
          emailNotifications: Boolean(
            s.notifications?.emailNotifications ??
              DEFAULT_NOTIFICATIONS.emailNotifications
          ),
        });
      } catch {
        if (!alive) return;

        // Si el endpoint falla o el pond no existe, no rompas la UI:
        setThresholds(DEFAULT_THRESHOLDS);
        setAiConfig(DEFAULT_AI);
        setNotifications(DEFAULT_NOTIFICATIONS);

        showToast({
          type: "error",
          text: `No pude cargar la configuración de "${pondId}" (usando valores por defecto).`,
        });
      } finally {
        if (alive) setIsLoading(false);
      }
    }

    load();
    return () => {
      alive = false;
    };
  }, [pondId]);

  // ✅ Guardar settings en backend (PUT /settings/{pond_id})
  const handleSave = async () => {
    if (!pondId) {
      showToast({
        type: "error",
        text: "Selecciona un estanque en el Header para guardar configuración.",
      });
      return;
    }

    const payload: SettingsPayload = { thresholds, aiConfig, notifications };

    setIsSaving(true);
    try {
      await savePondSettings(pondId, payload);
      showToast({ type: "success", text: "Configuración guardada correctamente." });
    } catch {
      showToast({ type: "error", text: "Error guardando la configuración." });
    } finally {
      setIsSaving(false);
    }
  };

  const handleExport = () => {
    if (!pondId) {
      showToast({
        type: "error",
        text: "Selecciona un estanque en el Header para exportar configuración.",
      });
      return;
    }

    const config = { thresholds, aiConfig, notifications };
    const blob = new Blob([JSON.stringify(config, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aquaguardian-config-${pondId}.json`;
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

  // ✅ Si NO hay pond seleccionado, muestra un panel informativo (no rompe nada)
  if (!pondId) {
    return (
      <div className="max-w-4xl">
        <div className="bg-white rounded-xl p-6 shadow-lg border border-gray-200">
          <p className="text-sm text-gray-700">
            Selecciona un estanque en el <b>Header</b> para ver y editar la configuración.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl space-y-6">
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
              Cargando configuración para pond: <b>{pondId}</b>…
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
          Umbrales de Alerta{" "}
          <span className="text-xs text-gray-500">(pond: {pondId})</span>
        </h3>

        <div className="space-y-6">
          {/* pH Range */}
          <div className="grid grid-cols-2 gap-4">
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
                  onChange={(e) =>
                    setThresholds({ ...thresholds, phMax: parseFloat(e.target.value) })
                  }
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-[#3FA9F5]"
                />
                <div className="flex items-center justify-between">
                  <span className="text-xs text-gray-500">7.0</span>
                  <span className="text-sm text-gray-900 font-semibold">
                    {thresholds.phMax.toFixed(1)}
                  </span>
                  <span className="text-xs text-gray-500">9.0</span>
                </div>
              </div>
            </div>
          </div>

          {/* Temperature Range */}
          <div className="grid grid-cols-2 gap-4">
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
          Configuración de IA
        </h3>

        <div className="space-y-4">
          <div>
            <label className="block text-sm text-gray-700 mb-3">
              Frecuencia de Inferencia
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
              Define con qué frecuencia el modelo LSTM realizará predicciones de riesgo.
              Valores más bajos consumen más recursos computacionales.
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
          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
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

          <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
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
        className="flex gap-4"
      >
        <button
          onClick={handleSave}
          disabled={isSaving}
          className="flex-1 px-6 py-3 bg-[#3FA9F5] text-white rounded-lg hover:bg-[#3FA9F5]/90 transition-all shadow-lg hover:shadow-xl disabled:opacity-50 flex items-center justify-center gap-2"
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
          className="px-6 py-3 bg-[#2ECC71] text-white rounded-lg hover:bg-[#27AE60] transition-all shadow-lg hover:shadow-xl flex items-center gap-2"
        >
          <Download className="w-5 h-5" />
          Exportar Configuración
        </button>

        <button
          onClick={handleReset}
          className="px-6 py-3 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-all shadow-lg hover:shadow-xl flex items-center gap-2"
        >
          <RotateCcw className="w-5 h-5" />
          Restaurar
        </button>
      </motion.div>
    </div>
  );
}
