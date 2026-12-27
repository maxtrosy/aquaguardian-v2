import type { ReactNode } from "react";
import { DEFAULT_RANGES, PARAMS, rangeText } from "../../utils/params";
import { Brand } from "../components/kit";

/**
 * Marco de las pantallas de acceso. A la izquierda el formulario; a la derecha,
 * solo en pantallas anchas, lo que el sistema vigila con sus rangos por defecto.
 */
export function AuthLayout({
  title,
  subtitle,
  children,
  wide,
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
  wide?: boolean;
}) {
  return (
    <div className="grid min-h-screen bg-panel lg:grid-cols-[minmax(0,1fr)_minmax(24rem,34rem)]">
      <main className="flex flex-col px-5 py-6 sm:px-10">
        <Brand />
        <div className={`mx-auto my-auto w-full py-10 ${wide ? "max-w-xl" : "max-w-sm"}`}>
          <h1 className="text-2xl text-ink">{title}</h1>
          {subtitle && <p className="mt-1 text-base text-soft">{subtitle}</p>}
          <div className="mt-6">{children}</div>
        </div>
      </main>

      <aside className="hidden flex-col justify-center bg-ok-band px-12 py-10 text-white lg:flex">
        <h2 className="max-w-md text-2xl">Revisa el agua antes de llegar al estanque.</h2>
        <p className="mt-2 max-w-md text-base text-ok-tint">
          AquaGuardian compara cada lectura con el rango que configuras y avisa cuando algo se sale.
        </p>
        <dl className="mt-8 max-w-md divide-y divide-white/25 border-y border-white/25">
          {PARAMS.map((param) => (
            <div key={param.key} className="flex items-baseline justify-between gap-4 py-2.5">
              <dt className="font-semibold">{param.name}</dt>
              <dd className="text-ok-tint">{rangeText(DEFAULT_RANGES[param.key], param.unit)}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-3 text-sm text-ok-tint">Rangos por defecto. Se ajustan por estanque.</p>
      </aside>
    </div>
  );
}
