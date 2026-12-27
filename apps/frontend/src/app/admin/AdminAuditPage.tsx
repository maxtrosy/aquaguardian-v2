import { useEffect, useMemo, useState } from "react";
import { RefreshCw } from "lucide-react";

import { listAuditLogs, type AuditLog } from "../../services/adminService";
import { formatDateTime } from "../../utils/date";
import { Button, Empty, Notice, Panel, SearchInput, Skeleton } from "../components/kit";
import { AdminShell } from "./AdminShell";
import { auditActionLabel, auditTargetLabel, errorMessage } from "./adminUtils";

export function AdminAuditPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState("");

  const refresh = async () => {
    setLoading(true);
    setMessage("");
    try {
      setLogs(await listAuditLogs(200));
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo cargar la auditoría."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
  }, []);

  const filteredLogs = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return logs;
    return logs.filter((log) =>
      [auditActionLabel(log.action), log.action, log.actor_user_id, log.target_type, log.target_id, log.request_id, JSON.stringify(log.metadata ?? {})]
        .join(" ")
        .toLowerCase()
        .includes(term)
    );
  }, [logs, query]);

  return (
    <AdminShell description="Quién hizo cada cambio administrativo y cuándo.">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <SearchInput label="Filtrar eventos" value={query} onChange={setQuery} placeholder="Buscar por persona, acción u objeto" />
        <Button icon={RefreshCw} onClick={refresh} busy={loading}>
          Actualizar
        </Button>
      </div>

      {message && <Notice tone="error">{message}</Notice>}

      <Panel flush>
        {loading && !logs.length ? (
          <Skeleton label="Cargando eventos" />
        ) : filteredLogs.length === 0 ? (
          <Empty
            title={query ? "Ningún evento coincide con la búsqueda" : "Todavía no hay eventos"}
            hint={query ? undefined : "Aquí quedan registradas las invitaciones, los cambios de rol y las asignaciones de estanques."}
          />
        ) : (
          <ul className="divide-y divide-line">
            {filteredLogs.map((log) => (
              <li key={log.id} className="grid gap-x-5 gap-y-1 px-4 py-3 md:grid-cols-[13rem_minmax(0,1fr)] md:px-5">
                <span className="text-sm text-soft">{formatDateTime(log.created_at)}</span>
                <div className="min-w-0">
                  <p className="break-words font-semibold text-ink">{auditActionLabel(log.action)}</p>
                  <p className="break-words text-sm text-soft">
                    Hecho por {log.actor_user_id || "el sistema"}
                    {log.target_id ? `. Afecta a: ${auditTargetLabel(log.target_type, log.target_id)}` : ""}
                  </p>
                  {(log.request_id || Object.keys(log.metadata ?? {}).length > 0) && (
                    <details className="mt-0.5 text-sm">
                      <summary className="inline-flex min-h-11 w-fit items-center font-semibold text-action md:min-h-8">Ver datos técnicos</summary>
                      {log.request_id && <p className="break-all text-soft">Solicitud {log.request_id}</p>}
                      <pre className="mt-1 whitespace-pre-wrap break-words rounded-control bg-ground p-3 text-sm">
                        {JSON.stringify(log.metadata ?? {}, null, 2)}
                      </pre>
                    </details>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </AdminShell>
  );
}
