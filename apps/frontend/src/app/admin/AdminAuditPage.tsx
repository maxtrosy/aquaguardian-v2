import { useEffect, useMemo, useState } from "react";
import { RefreshCw, Search } from "lucide-react";

import { listAuditLogs, type AuditLog } from "../../services/adminService";
import { formatDateTime } from "../../utils/date";
import { AdminShell } from "./AdminShell";
import { errorMessage } from "./adminUtils";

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
      setMessage(errorMessage(error, "No se pudo cargar la auditoria."));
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
      [log.action, log.actor_user_id, log.target_type, log.target_id, log.request_id, JSON.stringify(log.metadata ?? {})]
        .join(" ")
        .toLowerCase()
        .includes(term)
    );
  }, [logs, query]);

  return (
    <AdminShell title="Auditoria" description="Registro de acciones administrativas y cambios sensibles.">
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm">
        <div className="flex flex-col gap-3 border-b border-gray-200 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative max-w-md flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Filtrar por actor, accion, objetivo o metadata"
              className="h-10 w-full rounded-lg border border-gray-200 pl-9 pr-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
            />
          </div>
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-gray-200 px-3 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Actualizar
          </button>
        </div>

        {message && <div className="border-b border-gray-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">{message}</div>}

        {loading ? (
          <div className="p-8 text-center text-sm text-gray-500">Cargando auditoria...</div>
        ) : filteredLogs.length === 0 ? (
          <div className="p-8 text-center text-sm text-gray-500">Sin eventos de auditoria.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-sm">
              <thead className="bg-gray-50">
                <tr className="text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                  <th className="px-4 py-3">Fecha</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Accion</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3">Metadata</th>
                  <th className="px-4 py-3">Request</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 bg-white">
                {filteredLogs.map((log) => (
                  <tr key={log.id} className="align-top hover:bg-gray-50">
                    <td className="whitespace-nowrap px-4 py-3 text-gray-600">{formatDateTime(log.created_at)}</td>
                    <td className="px-4 py-3 text-gray-700">{log.actor_user_id || "-"}</td>
                    <td className="px-4 py-3 font-medium text-gray-900">{log.action}</td>
                    <td className="px-4 py-3 text-gray-700">
                      {(log.target_type || "-") + " / " + (log.target_id || "-")}
                    </td>
                    <td className="max-w-md px-4 py-3 text-xs text-gray-600">
                      <pre className="whitespace-pre-wrap rounded-md bg-gray-50 p-2">
                        {JSON.stringify(log.metadata ?? {}, null, 2)}
                      </pre>
                    </td>
                    <td className="px-4 py-3 text-gray-500">{log.request_id || "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AdminShell>
  );
}
