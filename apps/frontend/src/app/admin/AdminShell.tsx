import type { ReactNode } from "react";

type AdminShellProps = {
  /** Solo en subpaginas: la pagina principal ya tiene su titulo arriba. */
  title?: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
};

export function AdminShell({ title, description, action, children }: AdminShellProps) {
  return (
    <section className="space-y-4">
      {(title || description || action) && (
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="min-w-0">
            {title && <h3 className="text-xl text-ink">{title}</h3>}
            {description && <p className="max-w-prose text-base text-soft">{description}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
