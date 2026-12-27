const COLOMBIA_TIME_ZONE = "America/Bogota";

type DateInput = string | Date | number | null | undefined;

// La API guarda UTC y lo envia sin zona ("2026-12-24T19:43:00"). Sin la "Z" el
// navegador lo leeria como hora local y mostraria 5 horas de mas en Colombia.
const NAIVE_DATE_TIME = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/;

function parseDate(value: DateInput): Date | null {
  if (!value) return null;
  const date =
    value instanceof Date
      ? value
      : new Date(typeof value === "string" && NAIVE_DATE_TIME.test(value) ? `${value}Z` : value);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatDate(value: DateInput): string {
  const date = parseDate(value);
  if (!date) return "Sin registro";

  return new Intl.DateTimeFormat("es-CO", {
    timeZone: COLOMBIA_TIME_ZONE,
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(date);
}

export function formatTime(value: DateInput): string {
  const date = parseDate(value);
  if (!date) return "Sin registro";

  return new Intl.DateTimeFormat("es-CO", {
    timeZone: COLOMBIA_TIME_ZONE,
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  }).format(date);
}

export function formatDateTime(value: DateInput): string {
  const date = parseDate(value);
  if (!date) return "Sin registro";

  return `${formatDate(date)}, ${formatTime(date)}`;
}

export function formatChartTime(value: DateInput): string {
  const date = parseDate(value);
  if (!date) return "--:--";
  return formatTime(date);
}

export function formatChartDate(value: DateInput): string {
  const date = parseDate(value);
  if (!date) return "Sin registro";

  return new Intl.DateTimeFormat("es-CO", {
    timeZone: COLOMBIA_TIME_ZONE,
    day: "2-digit",
    month: "2-digit",
  }).format(date);
}

/** Marca de eje: hora si el tramo cabe en dia y medio, fecha si es mas largo. */
export function formatAxisTime(value: DateInput, spanMs: number): string {
  const date = parseDate(value);
  if (!date) return "";
  if (spanMs > 36 * 60 * 60 * 1000) return formatChartDate(date);

  return new Intl.DateTimeFormat("es-CO", {
    timeZone: COLOMBIA_TIME_ZONE,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(date);
}

export function formatRelativeTime(value: DateInput): string {
  const date = parseDate(value);
  if (!date) return "Sin registro";

  const diffSec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  if (diffSec < 60) return `Hace ${diffSec} s`;

  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `Hace ${diffMin} min`;

  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `Hace ${diffHr} h`;

  const diffDays = Math.floor(diffHr / 24);
  return `Hace ${diffDays} d`;
}

export function dateToMillis(value: DateInput): number {
  return parseDate(value)?.getTime() ?? Number.NaN;
}
