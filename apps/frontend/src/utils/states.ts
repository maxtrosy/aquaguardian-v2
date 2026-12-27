/** Traduce los estados que envia la API a un tono visual y a una palabra en espanol. */
export type Tone = "ok" | "warn" | "crit" | "off";

const TONES: Record<string, Tone> = {
  normal: "ok",
  ok: "ok",
  active: "ok",
  online: "ok",
  low: "warn",
  medium: "warn",
  warning: "warn",
  alert: "warn",
  high: "crit",
  critical: "crit",
  offline: "off",
  inactive: "off",
};

const LABELS: Record<string, string> = {
  normal: "Normal",
  ok: "Normal",
  active: "Activo",
  online: "En línea",
  low: "Bajo",
  medium: "Medio",
  warning: "Advertencia",
  alert: "Alerta",
  high: "Alto",
  critical: "Crítico",
  offline: "Sin conexión",
  inactive: "Inactivo",
};

function key(value?: string | null) {
  return String(value ?? "").trim().toLowerCase();
}

export function toneOf(value?: string | null): Tone {
  return TONES[key(value)] ?? "off";
}

export function labelOf(value?: string | null): string {
  return LABELS[key(value)] ?? (String(value ?? "").trim() || "Sin dato");
}

export type AlertLevel = "critical" | "warning" | "info";

export const ALERT_LEVELS: Record<AlertLevel, { label: string; tone: Tone }> = {
  critical: { label: "Crítica", tone: "crit" },
  warning: { label: "Advertencia", tone: "warn" },
  info: { label: "Informativa", tone: "off" },
};

export function alertLevelOf(severity?: string | null): AlertLevel {
  const s = key(severity);
  if (/crit|high|severe/.test(s)) return "critical";
  if (/info|low|ok|normal/.test(s)) return "info";
  return "warning";
}

/** Nombre legible del motor que produjo el analisis. */
export function engineLabel(modelVersion?: string | null): string {
  const v = String(modelVersion ?? "").trim();
  if (!v) return "Sin dato";
  if (v.startsWith("rules")) return `Reglas por rangos (${v})`;
  if (v.startsWith("pond-forecaster")) return `Rangos y pronóstico del estanque (${v})`;
  return v;
}
