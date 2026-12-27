import { useEffect, useState } from "react";
import { getEffectivePondSettings, type HistoryRow, type Parameters } from "../services/pondService";
import { dateToMillis } from "./date";
import type { Tone } from "./states";

export type ParamKey = "oxygen" | "ph" | "temperature" | "turbidity" | "ammonia" | "nitrite";
export type Range = { low: number | null; high: number | null };
export type Ranges = Record<ParamKey, Range>;

export type Param = {
  key: ParamKey;
  name: string;
  unit: string;
  digits: number;
  /** Extremos de la regla. Se amplian si una lectura se sale. */
  domain: [number, number];
  /** Los principales siempre se muestran; el resto, cuando se sale de rango. */
  main: boolean;
};

export const PARAMS: Param[] = [
  { key: "oxygen", name: "Oxígeno disuelto", unit: "mg/L", digits: 2, domain: [0, 12], main: true },
  { key: "ph", name: "pH", unit: "", digits: 2, domain: [4, 11], main: true },
  { key: "temperature", name: "Temperatura", unit: "°C", digits: 1, domain: [14, 38], main: true },
  { key: "turbidity", name: "Turbidez", unit: "NTU", digits: 1, domain: [0, 100], main: true },
  { key: "ammonia", name: "Amonio", unit: "mg/L", digits: 3, domain: [0, 1], main: false },
  { key: "nitrite", name: "Nitrito", unit: "mg/L", digits: 3, domain: [0, 1], main: false },
];

export const PARAM_BY_KEY = Object.fromEntries(PARAMS.map((p) => [p.key, p])) as Record<ParamKey, Param>;

/** Mismos valores por defecto que usa el motor de reglas de la API. */
export const DEFAULT_RANGES: Ranges = {
  oxygen: { low: 4, high: null },
  ph: { low: 6.5, high: 8.5 },
  temperature: { low: 20, high: 32 },
  turbidity: { low: null, high: 50 },
  ammonia: { low: null, high: 0.5 },
  nitrite: { low: null, high: 0.5 },
};

/** Por debajo de este oxigeno la lectura es critica, no solo baja. */
const OXYGEN_CRITICAL = 3;

/** Rangos configurados para el estanque: los mismos con los que la API clasifica. */
export function usePondRanges(pondId: string): Ranges {
  const [ranges, setRanges] = useState<Ranges>(DEFAULT_RANGES);

  useEffect(() => {
    let alive = true;
    setRanges(DEFAULT_RANGES);
    if (!pondId) return;

    getEffectivePondSettings(pondId)
      .then(({ effective }) => {
        if (!alive || !effective?.thresholds) return;
        const t = effective.thresholds;
        setRanges({
          oxygen: { low: t.oxygenMin, high: null },
          ph: { low: t.phMin, high: t.phMax },
          temperature: { low: t.tempMin, high: t.tempMax },
          turbidity: { low: null, high: t.turbidityMax },
          ammonia: { low: null, high: effective.ammonia_max ?? DEFAULT_RANGES.ammonia.high },
          nitrite: { low: null, high: effective.nitrite_max ?? DEFAULT_RANGES.nitrite.high },
        });
      })
      .catch(() => {
        /* se quedan los valores por defecto del motor */
      });

    return () => {
      alive = false;
    };
  }, [pondId]);

  return ranges;
}

export type ReadingState = { tone: Tone; label: string };

export function readingState(key: ParamKey, value: number, range: Range): ReadingState {
  if (!Number.isFinite(value)) return { tone: "off", label: "Sin dato" };
  if (key === "oxygen" && value < OXYGEN_CRITICAL) return { tone: "crit", label: "Crítico" };
  if (range.low != null && value < range.low) return { tone: "warn", label: "Bajo" };
  if (range.high != null && value > range.high) return { tone: "warn", label: "Alto" };
  return { tone: "ok", label: "En rango" };
}

export function rangeText(range: Range, unit: string): string {
  const u = unit ? ` ${unit}` : "";
  if (range.low != null && range.high != null) return `${range.low} a ${range.high}${u}`;
  if (range.low != null) return `mínimo ${range.low}${u}`;
  if (range.high != null) return `máximo ${range.high}${u}`;
  return "sin rango";
}

export function formatValue(param: Param, value: number): string {
  return Number.isFinite(value) ? value.toFixed(param.digits) : "Sin dato";
}

/** El valor de un parametro, o NaN si esa vez no se midio. `Number(null)` daria 0. */
export function valueOf(row: Parameters, key: ParamKey): number {
  const value = row[key];
  return value == null ? Number.NaN : Number(value);
}

/** La ultima lectura que trae el parametro. Una sonda que fallo no borra lo que ya se sabia. */
export function lastKnown(rows: HistoryRow[], key: ParamKey): { value: number; timestamp: string; isLatest: boolean } | null {
  for (let i = rows.length - 1; i >= 0; i--) {
    const value = valueOf(rows[i], key);
    if (Number.isFinite(value)) return { value, timestamp: rows[i].timestamp, isLatest: i === rows.length - 1 };
  }
  return null;
}

/** Cambio frente a la lectura mas cercana a una hora antes, con el tiempo real transcurrido. */
export function changeOverHour(rows: HistoryRow[], key: ParamKey): { delta: number; elapsed: string } | null {
  const last = rows[rows.length - 1];
  const measured = rows.slice(0, -1).filter((row) => Number.isFinite(valueOf(row, key)));
  if (!measured.length) return null;
  const end = dateToMillis(last.timestamp);
  const target = end - 60 * 60 * 1000;

  let ref = measured[0];
  for (const row of measured) {
    if (Math.abs(dateToMillis(row.timestamp) - target) < Math.abs(dateToMillis(ref.timestamp) - target)) ref = row;
  }

  const delta = valueOf(last, key) - valueOf(ref, key);
  const minutes = Math.round((end - dateToMillis(ref.timestamp)) / 60000);
  if (!Number.isFinite(delta) || minutes < 1) return null;
  const elapsed = minutes < 90 ? `${minutes} min` : `${Math.round(minutes / 60)} h`;
  return { delta, elapsed };
}
