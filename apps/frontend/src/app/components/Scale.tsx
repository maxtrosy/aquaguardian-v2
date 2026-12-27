import { cx } from "./kit";
import type { Tone } from "../../utils/states";

const MARKER: Record<Tone, string> = {
  ok: "bg-ink",
  warn: "bg-warn",
  crit: "bg-crit",
  off: "bg-edge",
};

/**
 * Regla de lectura, como la mira graduada de un estanque: la franja verde es el
 * rango configurado, la marca es la lectura actual y la linea fina es el
 * recorrido reciente. Responde de un vistazo "que tan lejos esta de salirse".
 */
export function Scale({
  value,
  domain,
  low,
  high,
  tone,
  trail,
  label,
}: {
  value: number;
  domain: [number, number];
  low: number | null;
  high: number | null;
  tone: Tone;
  /** Minimo y maximo recientes. */
  trail?: [number, number] | null;
  label: string;
}) {
  const known = Number.isFinite(value);
  const from = Math.min(domain[0], known ? value : domain[0], trail?.[0] ?? domain[0]);
  const to = Math.max(domain[1], known ? value : domain[1], trail?.[1] ?? domain[1]);
  const at = (v: number) => ((v - from) / (to - from || 1)) * 100;

  const start = at(low ?? from);
  const end = at(high ?? to);

  return (
    <div role="img" aria-label={label} className="w-full min-w-0 pt-1">
      <div className="relative h-4">
        <div className="absolute inset-x-0 inset-y-0.5 rounded-[2px] bg-side" />
        <div
          className={cx("absolute inset-y-0.5 bg-ok-tint", low != null && "border-l-2 border-ok", high != null && "border-r-2 border-ok")}
          style={{ left: `${start}%`, width: `${Math.max(0, end - start)}%` }}
        />
        {trail && (
          <div
            className="absolute top-1/2 h-0.5 -translate-y-1/2 bg-edge"
            style={{ left: `${at(trail[0])}%`, width: `${Math.max(0.5, at(trail[1]) - at(trail[0]))}%` }}
          />
        )}
        {known && (
          <div
            className={cx("absolute -inset-y-0.5 w-1.5 -translate-x-1/2 rounded-[2px] ring-2 ring-panel transition-[left] duration-200", MARKER[tone])}
            style={{ left: `${at(value)}%` }}
          />
        )}
      </div>
      <div className="relative mt-0.5 h-5 text-xs text-soft" aria-hidden="true">
        {low != null && (
          <span className="absolute -translate-x-1/2" style={{ left: `${start}%` }}>
            {low}
          </span>
        )}
        {high != null && (
          <span className="absolute -translate-x-1/2" style={{ left: `${end}%` }}>
            {high}
          </span>
        )}
      </div>
    </div>
  );
}
