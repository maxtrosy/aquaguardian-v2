import { useMemo } from "react";
import { ArrowDown, ArrowUp, Minus } from "lucide-react";

import type { HistoryRow } from "../../services/pondService";
import { formatRelativeTime } from "../../utils/date";
import {
  changeOverHour,
  formatValue,
  lastKnown,
  PARAMS,
  rangeText,
  readingState,
  valueOf,
  type Ranges,
} from "../../utils/params";
import { Scale } from "./Scale";
import { cx, Tag } from "./kit";

/** Una fila por parametro: valor, regla con el rango configurado, cambio y estado. */
export function Readings({ rows, ranges, all = false }: { rows: HistoryRow[]; ranges: Ranges; all?: boolean }) {
  const latest = rows[rows.length - 1];

  const items = useMemo(() => {
    if (!latest) return [];
    return PARAMS.map((param) => {
      const known = lastKnown(rows, param.key);
      const value = known?.value ?? Number.NaN;
      const isOld = known != null && !known.isLatest;
      const range = ranges[param.key];
      const recent = rows
        .slice(-24)
        .map((row) => valueOf(row, param.key))
        .filter(Number.isFinite);
      const trail: [number, number] | null = recent.length > 1 ? [Math.min(...recent), Math.max(...recent)] : null;
      // Un valor viejo se muestra, pero ya no dice como esta el agua.
      const state = readingState(param.key, isOld ? Number.NaN : value, range);
      const change = isOld ? null : changeOverHour(rows, param.key);
      return { param, value, range, trail, state, change, since: isOld ? known.timestamp : null };
    }).filter((item) => all || item.param.main || item.state.tone === "warn" || item.state.tone === "crit");
  }, [rows, latest, ranges, all]);

  return (
    <div className="@container">
      <ul className="divide-y divide-line border-t border-line">
        {items.map(({ param, value, range, trail, state, change, since }) => {
          const Arrow = !change || Math.abs(change.delta) < 10 ** -param.digits ? Minus : change.delta > 0 ? ArrowUp : ArrowDown;
          return (
            <li
              key={param.key}
              className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 px-4 py-3 md:px-5 @3xl:grid-cols-[11rem_8.5rem_minmax(0,1fr)_8.5rem_7rem]"
            >
              <span className="text-base font-semibold text-ink">{param.name}</span>
              <span className="col-start-1 row-start-2 whitespace-nowrap @3xl:col-start-2 @3xl:row-start-1">
                <span className={cx("font-bold", Number.isFinite(value) ? "text-2xl" : "text-base", since ? "text-soft" : "text-ink")}>
                  {formatValue(param, value)}
                </span>
                {param.unit && Number.isFinite(value) && <span className="ml-1 text-sm text-soft">{param.unit}</span>}
              </span>
              <span className="col-span-2 @3xl:col-span-1 @3xl:col-start-3 @3xl:row-start-1">
                <Scale
                  value={value}
                  domain={param.domain}
                  low={range.low}
                  high={range.high}
                  tone={state.tone}
                  trail={trail}
                  label={`${param.name}: ${formatValue(param, value)} ${param.unit}. Rango configurado: ${rangeText(range, param.unit)}.`}
                />
              </span>
              <span className="col-start-2 row-start-2 flex items-center justify-end gap-1 text-right text-sm text-soft @3xl:justify-start @3xl:whitespace-nowrap @3xl:text-left @3xl:col-start-4 @3xl:row-start-1">
                {change ? (
                  <>
                    <Arrow className="h-4 w-4 shrink-0" aria-hidden="true" />
                    {change.delta > 0 ? "+" : ""}
                    {change.delta.toFixed(param.digits)} en {change.elapsed}
                  </>
                ) : since ? (
                  formatRelativeTime(since)
                ) : (
                  Number.isFinite(value) && "Sin comparación"
                )}
              </span>
              <span className="col-start-2 row-start-1 justify-self-end @3xl:col-start-5">
                <Tag tone={state.tone}>{state.label}</Tag>
              </span>
            </li>
          );
        })}
      </ul>
      <p className="border-t border-line px-4 py-2.5 text-sm text-soft md:px-5">
        La franja verde es el rango configurado. La línea fina es el recorrido de las últimas {Math.min(rows.length, 24)} lecturas.
      </p>
    </div>
  );
}
