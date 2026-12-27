/** Piezas compartidas de la interfaz. Un solo boton, un solo campo, una sola etiqueta de estado. */
import {
  useEffect,
  useRef,
  useState,
  type ButtonHTMLAttributes,
  type InputHTMLAttributes,
  type ReactNode,
} from "react";
import {
  CircleCheck,
  CircleSlash,
  Eye,
  EyeOff,
  Info,
  LoaderCircle,
  OctagonAlert,
  Search,
  TriangleAlert,
  X,
  type LucideIcon,
} from "lucide-react";
import type { Tone } from "../../utils/states";

export function cx(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(" ");
}

// ── Marca ────────────────────────────────────────────────────────────────────

export function Brand({ onDark = false }: { onDark?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <img src="/icon.svg" alt="" width={32} height={32} className="h-8 w-8" />
      <span className={cx("text-lg font-bold", onDark ? "text-white" : "text-ink")}>AquaGuardian</span>
    </span>
  );
}

// ── Botones ──────────────────────────────────────────────────────────────────

const BUTTON_VARIANTS = {
  primary: "bg-action text-white hover:bg-action-deep active:bg-ink",
  secondary: "border border-edge bg-panel text-ink hover:border-ink hover:bg-ground active:bg-side",
  danger: "border border-crit bg-panel text-crit hover:bg-crit-tint active:bg-crit active:text-white",
  quiet: "text-action underline-offset-4 hover:bg-action-tint active:text-action-deep",
} as const;

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: keyof typeof BUTTON_VARIANTS;
  icon?: LucideIcon;
  busy?: boolean;
};

export function Button({ variant = "secondary", icon: Icon, busy, className, children, disabled, ...rest }: ButtonProps) {
  const Lead = busy ? LoaderCircle : Icon;
  return (
    <button
      type="button"
      disabled={disabled || busy}
      className={cx(
        "inline-flex min-h-11 items-center justify-center gap-2 rounded-control px-4 text-sm font-semibold transition-colors",
        "disabled:cursor-not-allowed disabled:opacity-55",
        BUTTON_VARIANTS[variant],
        className
      )}
      {...rest}
    >
      {Lead && <Lead className={cx("h-4 w-4 shrink-0", busy && "animate-spin")} aria-hidden="true" />}
      {children}
    </button>
  );
}

type IconButtonProps = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "aria-label"> & {
  label: string;
  icon: LucideIcon;
  danger?: boolean;
};

export function IconButton({ label, icon: Icon, danger, className, ...rest }: IconButtonProps) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={cx(
        "inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-control text-soft transition-colors",
        "disabled:cursor-not-allowed disabled:opacity-45",
        danger ? "hover:bg-crit-tint hover:text-crit" : "hover:bg-side hover:text-ink",
        className
      )}
      {...rest}
    >
      <Icon className="h-5 w-5" aria-hidden="true" />
    </button>
  );
}

export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
  disabled,
}: {
  label: string;
  options: ReadonlyArray<{ id: T; label: string }>;
  value: T;
  onChange: (id: T) => void;
  disabled?: boolean;
}) {
  return (
    <div role="group" aria-label={label} className="flex max-w-full flex-wrap gap-1.5">
      {options.map((option) => {
        const on = option.id === value;
        return (
          <button
            key={option.id}
            type="button"
            aria-pressed={on}
            disabled={disabled}
            onClick={() => onChange(option.id)}
            className={cx(
              "min-h-11 rounded-control border px-3 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-55",
              on
                ? "border-action bg-action-tint text-action-deep"
                : "border-transparent text-soft hover:border-edge hover:text-ink"
            )}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}

// ── Estado ───────────────────────────────────────────────────────────────────

const TONE_ICON: Record<Tone, LucideIcon> = {
  ok: CircleCheck,
  warn: TriangleAlert,
  crit: OctagonAlert,
  off: CircleSlash,
};

const TONE_TAG: Record<Tone, string> = {
  ok: "bg-ok-tint text-ok",
  warn: "bg-warn-tint text-warn",
  crit: "bg-crit-tint text-crit",
  off: "bg-side text-soft",
};

/** Estado con icono y palabra: nunca depende solo del color. */
export function Tag({ tone, children, icon }: { tone: Tone; children: ReactNode; icon?: LucideIcon }) {
  const Icon = icon ?? TONE_ICON[tone];
  return (
    <span
      className={cx(
        "inline-flex w-fit items-center gap-1.5 whitespace-nowrap rounded-tag px-2 py-0.5 text-sm font-semibold",
        TONE_TAG[tone]
      )}
    >
      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
      {children}
    </span>
  );
}

export function Notice({
  tone = "info",
  children,
  onClose,
}: {
  tone?: "info" | "ok" | "error";
  children: ReactNode;
  onClose?: () => void;
}) {
  const Icon = tone === "ok" ? CircleCheck : tone === "error" ? OctagonAlert : Info;
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cx(
        "flex items-start gap-2.5 rounded-control px-3.5 py-2.5 text-sm",
        tone === "ok" && "bg-ok-tint text-ok",
        tone === "error" && "bg-crit-tint text-crit",
        tone === "info" && "bg-action-tint text-action-deep"
      )}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 break-words">{children}</div>
      {onClose && (
        <button type="button" onClick={onClose} aria-label="Cerrar aviso" className="-m-2.5 p-3">
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
    </div>
  );
}

// ── Superficies ──────────────────────────────────────────────────────────────

export function Panel({
  title,
  hint,
  aside,
  children,
  className,
  flush,
}: {
  title?: string;
  hint?: ReactNode;
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
  /** Sin relleno: para listas y tablas que llegan al borde. */
  flush?: boolean;
}) {
  return (
    <section className={cx("min-w-0 rounded-panel border border-line bg-panel", className)}>
      {(title || aside) && (
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 pt-4 md:px-5">
          {title && (
            <div className="min-w-0">
              <h3 className="text-lg text-ink">{title}</h3>
              {hint && <p className="text-sm text-soft">{hint}</p>}
            </div>
          )}
          {aside}
        </div>
      )}
      <div className={cx(flush ? (title || aside ? "mt-3" : "") : "p-4 md:p-5", !flush && (title || aside) ? "pt-3 md:pt-3" : null)}>
        {children}
      </div>
    </section>
  );
}

export function Empty({ title, hint, action }: { title: string; hint?: ReactNode; action?: ReactNode }) {
  return (
    <div className="max-w-prose px-4 py-6 md:px-5">
      <p className="font-semibold text-ink">{title}</p>
      {hint && <p className="mt-1 text-sm text-soft">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Skeleton({ label, rows = 4 }: { label: string; rows?: number }) {
  return (
    <div role="status" className="space-y-3 p-4 md:p-5">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="h-10 animate-pulse rounded-control bg-side" />
      ))}
    </div>
  );
}

/** Pares dato/valor en filas. */
export function Facts({ items }: { items: Array<{ label: string; value: ReactNode }> }) {
  return (
    <dl className="divide-y divide-line">
      {items.map((item) => (
        <div key={item.label} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5 py-2">
          <dt className="text-sm text-soft">{item.label}</dt>
          <dd className="min-w-0 break-words text-sm font-semibold text-ink">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

// ── Formularios ──────────────────────────────────────────────────────────────

export const inputClass = cx(
  "min-h-11 w-full min-w-0 rounded-control border border-edge bg-panel px-3 text-base text-ink transition-colors",
  "placeholder:text-soft hover:border-ink aria-[invalid=true]:border-crit",
  "disabled:cursor-not-allowed disabled:border-line disabled:bg-ground disabled:text-soft"
);

/** Los <select> usan la misma flecha en toda la aplicacion (ver .chevron en theme.css). */
export const selectClass = cx(inputClass, "chevron appearance-none truncate pr-10");

export function Field({
  id,
  label,
  hint,
  error,
  children,
}: {
  id: string;
  label: string;
  hint?: ReactNode;
  error?: string;
  children: ReactNode;
}) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1.5 block text-sm font-semibold text-ink">
        {label}
      </label>
      {children}
      {error && (
        <p role="alert" className="mt-1.5 text-sm text-crit">
          {error}
        </p>
      )}
      {hint && <div className="mt-1.5 text-sm text-soft">{hint}</div>}
    </div>
  );
}

export function PasswordInput(props: Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "className">) {
  const [visible, setVisible] = useState(false);
  const Icon = visible ? EyeOff : Eye;
  return (
    <div className="relative">
      <input {...props} type={visible ? "text" : "password"} className={cx(inputClass, "pr-12")} />
      <button
        type="button"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
        className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-control text-soft hover:text-ink"
      >
        <Icon className="h-5 w-5" aria-hidden="true" />
      </button>
    </div>
  );
}

export function SearchInput({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <div className="relative w-full min-w-0 sm:max-w-sm">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-soft" aria-hidden="true" />
      <input
        type="search"
        aria-label={label}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        className={cx(inputClass, "pl-9")}
      />
    </div>
  );
}

export function Switch({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center justify-between gap-4 py-3">
      <span className="min-w-0">
        <span className="block text-sm font-semibold text-ink">{label}</span>
        {hint && <span className="block text-sm text-soft">{hint}</span>}
      </span>
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="peer sr-only"
      />
      <span
        aria-hidden="true"
        className={cx(
          "relative h-7 w-12 shrink-0 rounded-full border border-edge bg-side transition-colors",
          "after:absolute after:left-0.5 after:top-0.5 after:h-[1.375rem] after:w-[1.375rem] after:rounded-full after:bg-edge after:transition-all",
          "peer-checked:border-action peer-checked:bg-action peer-checked:after:translate-x-5 peer-checked:after:bg-white",
          "peer-focus-visible:outline-3 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-action"
        )}
      />
    </label>
  );
}

// ── Capas ────────────────────────────────────────────────────────────────────

function useDialog(open: boolean, onClose: () => void, keepOpen = false) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    if (open && !node.open) node.showModal();
    if (!open && node.open) node.close();
    document.body.style.overflow = open ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [open]);

  return {
    ref,
    onCancel: (event: React.SyntheticEvent) => {
      event.preventDefault();
      if (!keepOpen) onClose();
    },
    onClick: (event: React.MouseEvent) => {
      if (event.target === ref.current && !keepOpen) onClose();
    },
  };
}

/** Panel lateral. `side="left"` es el menu en celular. */
export function Sheet({
  open,
  onClose,
  label,
  title,
  side = "right",
  children,
}: {
  open: boolean;
  onClose: () => void;
  label: string;
  title?: ReactNode;
  side?: "left" | "right";
  children: ReactNode;
}) {
  const dialog = useDialog(open, onClose);
  return (
    <dialog {...dialog} aria-label={label} data-side={side} className="sheet">
      {open && (
        <div className="flex h-full flex-col">
          {title && (
            <div className="flex items-center justify-between gap-3 border-b border-line py-2 pl-4 pr-2 md:pl-5">
              <h2 className="text-lg text-ink">{title}</h2>
              <IconButton label="Cerrar" icon={X} onClick={onClose} />
            </div>
          )}
          <div className="min-h-0 flex-1 overflow-y-auto">{children}</div>
        </div>
      )}
    </dialog>
  );
}

export function Modal({
  open,
  onClose,
  title,
  children,
  keepOpen,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  /** Solo se cierra con sus botones, para lo que no se puede volver a ver. */
  keepOpen?: boolean;
}) {
  const dialog = useDialog(open, onClose, keepOpen);
  return (
    <dialog {...dialog} aria-label={title} className="modal">
      {open && (
        <div className="p-5">
          <div className="mb-4 flex items-start justify-between gap-3">
            <h2 className="text-xl text-ink">{title}</h2>
            {!keepOpen && <IconButton label="Cerrar" icon={X} onClick={onClose} className="-mr-2 -mt-2" />}
          </div>
          {children}
        </div>
      )}
    </dialog>
  );
}
