import { useEffect, useState } from "react";
import { Download, RotateCcw, Save } from "lucide-react";
import {
  getPonds,
  getGlobalSettings,
  updateGlobalSettings,
  getEffectivePondSettings,
  updatePondOverride,
  deletePondOverride,
  type PondInfo,
  type SettingsPayload,
  type SettingsResponse,
  type ThresholdsConfig,
  type AIConfig,
  type NotificationConfig,
} from "../../services/pondService";
import { Button, cx, Notice, Panel, selectClass, Switch } from "./kit";

// Defaults (si el backend no tiene settings aún)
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

function SliderField({
  id,
  label,
  value,
  min,
  max,
  step,
  text,
  onChange,
}: {
  id: string;
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  text: string;
  onChange: (value: number) => void;
}) {
  return (
    <div className="min-w-0">
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} className="text-sm font-semibold text-ink">
          {label}
        </label>
        <span className="whitespace-nowrap text-lg font-bold text-ink" data-testid={`${id}-value`}>
          {text}
        </span>
      </div>
      <input
        id={id}
        data-testid={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="block w-full"
      />
      <div className="-mt-2 flex justify-between text-sm text-soft" aria-hidden="true">
        <span>{min}</span>
        <span>{max}</span>
      </div>
    </div>
  );
}

export function SettingsTab({ selectedPond }: SettingsTabProps) {
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [scope, setScope] = useState<string>(selectedPond?.trim() || GLOBAL_SCOPE);

  const [thresholds, setThresholds] = useState<ThresholdsConfig>(DEFAULT_THRESHOLDS);
  const [aiConfig, setAiConfig] = useState<AIConfig>(DEFAULT_AI);
  const [notifications, setNotifications] = useState<NotificationConfig>(DEFAULT_NOTIFICATIONS);

  // El estanque elegido tiene valores propios guardados.
  const [hasOverride, setHasOverride] = useState(false);

  const [isSaving, setIsSaving] = useState(false);
  // Hasta que llegan los valores guardados no se puede editar: guardar los de fabrica
  // que se ven mientras tanto borraria los de verdad.
  const [loadState, setLoadState] = useState<"loading" | "ready" | "failed">("loading");

  const [attempt, setAttempt] = useState(0);

  const [toast, setToast] = useState<
    | { type: "success"; text: string }
    | { type: "error"; text: string }
    | null
  >(null);

  const setThreshold = (key: keyof ThresholdsConfig) => (value: number) =>
    setThresholds((prev) => ({ ...prev, [key]: value }));

  const showToast = (t: NonNullable<typeof toast>) => {
    setToast(t);
    window.setTimeout(() => setToast(null), 4000);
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
      setLoadState("loading");
      try {
        if (scope === GLOBAL_SCOPE) {
          const s = await getGlobalSettings();
          if (!alive) return;
          applySettings(s);
          setHasOverride(false);
        } else {
          const res = await getEffectivePondSettings(scope);
          if (!alive) return;
          applySettings(res.effective);
          setHasOverride(Boolean(res.override));
        }
        setLoadState("ready");
      } catch {
        if (alive) setLoadState("failed");
      }
    }

    load();
    return () => {
      alive = false;
    };
  }, [scope, attempt]);

  const handleSave = async () => {
    const payload: SettingsPayload = { thresholds, aiConfig, notifications };

    setIsSaving(true);
    try {
      if (scope === GLOBAL_SCOPE) {
        await updateGlobalSettings(payload);
      } else {
        await updatePondOverride(scope, payload);
        setHasOverride(true);
      }
      showToast({ type: "success", text: "Configuración guardada correctamente." });
    } catch (e: any) {
      showToast({ type: "error", text: `No se guardó la configuración. ${e.message}` });
    } finally {
      setIsSaving(false);
    }
  };

  const handleUseGeneral = async () => {
    if (!confirm("¿Borrar los valores propios de este estanque y usar los generales?")) return;
    setIsSaving(true);
    try {
      const res = await deletePondOverride(scope);
      applySettings(res.effective);
      setHasOverride(false);
      showToast({ type: "success", text: "Este estanque ya usa los valores generales." });
    } catch (e: any) {
      showToast({ type: "error", text: `No se guardó el cambio. ${e.message}` });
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
    if (confirm("¿Volver a los valores predeterminados? No se aplican hasta que guardes.")) {
      setThresholds(DEFAULT_THRESHOLDS);
      setAiConfig(DEFAULT_AI);
      setNotifications(DEFAULT_NOTIFICATIONS);
      showToast({ type: "success", text: "Valores predeterminados listos. Guarda los cambios para aplicarlos." });
    }
  };

  return (
    <div className="max-w-3xl space-y-5">
      <div className="flex flex-col gap-1.5 sm:max-w-sm">
        <label htmlFor="settings-scope" className="text-sm font-semibold text-ink">
          Ámbito de configuración
        </label>
        <select
          id="settings-scope"
          value={scope}
          onChange={(e) => setScope(e.target.value)}
          className={selectClass}
        >
          <option value={GLOBAL_SCOPE}>Todos los estanques</option>
          {ponds.map((p) => (
            <option key={p.pond_id} value={p.pond_id}>
              {p.name || p.pond_id}
            </option>
          ))}
        </select>
        <p className="text-sm text-soft">
          {scope === GLOBAL_SCOPE
            ? "Se aplica a tus estanques que no tienen valores propios."
            : loadState !== "ready"
              ? "Solo se aplica a este estanque."
              : hasOverride
                ? "Este estanque tiene valores propios."
                : "Este estanque usa los valores generales. Si guardas aquí, pasa a tener los suyos."}
        </p>
        {hasOverride && loadState === "ready" && (
          <Button variant="quiet" className="-ml-3 self-start px-3" disabled={isSaving} onClick={() => void handleUseGeneral()}>
            Usar los valores generales
          </Button>
        )}
      </div>

      {loadState === "failed" && (
        <Notice tone="error">
          No se pudo cargar la configuración, así que no se puede editar.{" "}
          <button type="button" className="font-semibold underline" onClick={() => setAttempt((n) => n + 1)}>
            Volver a intentar
          </button>
        </Notice>
      )}

      {loadState !== "failed" && (
        <fieldset
          disabled={loadState !== "ready"}
          aria-busy={loadState === "loading"}
          aria-label="Valores de la configuración"
          className={cx("min-w-0 space-y-5 transition-opacity", loadState !== "ready" && "opacity-55")}
        >
          <Panel
            title="Rangos permitidos"
            hint="Con estos valores se clasifican las lecturas, se crean las alertas y se calcula el riesgo."
          >
            <div className="grid gap-x-8 gap-y-6 sm:grid-cols-2">
              <SliderField id="ph-min" label="pH mínimo" min={5} max={7} step={0.1} value={thresholds.phMin} text={thresholds.phMin.toFixed(1)} onChange={setThreshold("phMin")} />
              <SliderField id="ph-max" label="pH máximo" min={7} max={9} step={0.1} value={thresholds.phMax} text={thresholds.phMax.toFixed(1)} onChange={setThreshold("phMax")} />
              <SliderField id="temp-min" label="Temperatura mínima" min={18} max={25} step={0.5} value={thresholds.tempMin} text={`${thresholds.tempMin.toFixed(1)} °C`} onChange={setThreshold("tempMin")} />
              <SliderField id="temp-max" label="Temperatura máxima" min={25} max={32} step={0.5} value={thresholds.tempMax} text={`${thresholds.tempMax.toFixed(1)} °C`} onChange={setThreshold("tempMax")} />
              <SliderField id="oxygen-min" label="Oxígeno disuelto mínimo" min={2} max={8} step={0.5} value={thresholds.oxygenMin} text={`${thresholds.oxygenMin.toFixed(1)} mg/L`} onChange={setThreshold("oxygenMin")} />
              <SliderField id="turbidity-max" label="Turbidez máxima" min={10} max={100} step={5} value={thresholds.turbidityMax} text={`${thresholds.turbidityMax} NTU`} onChange={setThreshold("turbidityMax")} />
            </div>
          </Panel>

          <Panel
            title="Frecuencia de monitoreo"
            hint="Cada cuánto se recomienda enviar mediciones. El análisis corre cuando llega una medición, no en un horario fijo."
          >
            <SliderField
              id="frequency"
              label="Una medición cada"
              min={1}
              max={30}
              step={1}
              value={aiConfig.inferenceFrequency}
              text={aiConfig.inferenceFrequency === 1 ? "1 minuto" : `${aiConfig.inferenceFrequency} minutos`}
              onChange={(value) => setAiConfig({ ...aiConfig, inferenceFrequency: value })}
            />
          </Panel>

          <Panel title="Notificaciones">
            <div className="divide-y divide-line">
              <Switch
                label="Alertas automáticas"
                hint="Crear una alerta cuando se detecte una anomalía."
                checked={notifications.autoAlerts}
                onChange={(autoAlerts) => setNotifications({ ...notifications, autoAlerts })}
              />
              <Switch
                label="Correo electrónico"
                hint="Avisar al dueño del estanque cuando haya una alerta nueva o una empeore."
                checked={notifications.emailNotifications}
                onChange={(emailNotifications) => setNotifications({ ...notifications, emailNotifications })}
              />
            </div>
          </Panel>
        </fieldset>
      )}

      {toast && <Notice tone={toast.type === "success" ? "ok" : "error"}>{toast.text}</Notice>}

      <div className="flex flex-col gap-2 sm:flex-row">
        <Button variant="primary" icon={Save} onClick={handleSave} busy={isSaving} disabled={loadState !== "ready"} data-testid="save-settings">
          {isSaving ? "Guardando" : "Guardar cambios"}
        </Button>
        <Button icon={RotateCcw} onClick={handleReset} disabled={loadState !== "ready"}>
          Valores predeterminados
        </Button>
        <Button variant="quiet" icon={Download} onClick={handleExport} disabled={loadState !== "ready"}>
          Exportar JSON
        </Button>
      </div>
    </div>
  );
}
