import { useEffect, useMemo, useState } from "react";
import { CheckSquare, Link, Square, X } from "lucide-react";

import { assignPond, assignmentLabel, assignmentPondIds, removePondAssignment, type AdminUser } from "../../services/adminService";
import { getPonds, type PondInfo } from "../../services/pondService";
import { errorMessage } from "./adminUtils";

type PondAssignmentEditorProps = {
  user: AdminUser;
  onChanged: () => void | Promise<void>;
  compact?: boolean;
};

export function PondAssignmentEditor({ user, onChanged, compact = false }: PondAssignmentEditorProps) {
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [message, setMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [savingPondId, setSavingPondId] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    getPonds()
      .then((items) => {
        if (alive) setPonds(items);
      })
      .catch(() => {
        if (alive) setPonds([]);
      });
    return () => {
      alive = false;
    };
  }, []);

  const assignedIds = useMemo(() => assignmentPondIds(user), [user.pond_assignments]);
  const assigned = useMemo(() => new Set(assignedIds), [assignedIds]);

  const refreshAfterChange = async () => {
    await onChanged();
  };

  const handleToggle = async (pondId: string, checked: boolean) => {
    setIsSaving(true);
    setSavingPondId(pondId);
    setMessage("");
    try {
      if (checked) {
        await assignPond(user.id, pondId);
      } else {
        await removePondAssignment(user.id, pondId);
      }
      await refreshAfterChange();
    } catch (error) {
      setMessage(errorMessage(error, checked ? "No se pudo asignar el estanque." : "No se pudo quitar la asignacion."));
    } finally {
      setIsSaving(false);
      setSavingPondId(null);
    }
  };

  const handleRemove = async (pondId: string) => {
    if (!window.confirm(`Quitar el estanque ${pondId} de ${user.email}?`)) return;
    setIsSaving(true);
    setMessage("");
    try {
      await removePondAssignment(user.id, pondId);
      await refreshAfterChange();
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo quitar la asignacion."));
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className={compact ? "space-y-3" : "rounded-lg border border-gray-200 bg-white p-4 shadow-sm space-y-4"}>
      {!compact && (
        <div>
          <h4 className="text-sm font-semibold text-gray-900">Estanques asignados</h4>
          <p className="text-xs text-gray-500">Controla asignaciones explicitas; el usuario podria tener acceso adicional por propiedad o rol.</p>
        </div>
      )}

      <div className="flex min-w-0 flex-wrap gap-2">
        {user.pond_assignments.length ? (
          user.pond_assignments.map((assignment) => (
            <span
              key={assignment.pond_id}
              className="inline-flex max-w-full items-center gap-2 rounded-md border border-blue-100 bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-800"
            >
              <Link className="h-3.5 w-3.5" />
              <span className="min-w-0 truncate">{assignmentLabel(assignment)}</span>
              <button
                type="button"
                onClick={() => handleRemove(assignment.pond_id)}
                disabled={isSaving}
                className="rounded p-0.5 hover:bg-blue-100 disabled:opacity-50"
                aria-label={`Quitar ${assignment.pond_id}`}
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))
        ) : (
          <p className="text-sm text-gray-500">Sin asignaciones explicitas.</p>
        )}
      </div>

      <div className="space-y-2 rounded-lg border border-gray-200 bg-gray-50 p-3">
        <p className="text-xs font-medium uppercase tracking-wide text-gray-500">Todos los estanques</p>
        {ponds.length ? (
          <div className="grid gap-2 sm:grid-cols-2">
            {ponds.map((pond) => {
              const checked = assigned.has(pond.pond_id);
              const busy = savingPondId === pond.pond_id;
              return (
                <button
                  key={pond.pond_id}
                  type="button"
                  disabled={isSaving}
                  onClick={() => handleToggle(pond.pond_id, !checked)}
                  className={[
                    "flex min-h-12 items-center gap-3 rounded-lg border px-3 py-2 text-left text-sm transition-colors disabled:cursor-not-allowed disabled:opacity-60",
                    checked ? "border-blue-200 bg-blue-50 text-blue-900" : "border-gray-200 bg-white text-gray-700 hover:bg-gray-50",
                  ].join(" ")}
                >
                  {checked ? <CheckSquare className="h-4 w-4 shrink-0" /> : <Square className="h-4 w-4 shrink-0" />}
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium">{pond.name || pond.pond_id}</span>
                    <span className="block truncate text-xs opacity-70">{pond.pond_id}</span>
                  </span>
                  {busy && <span className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-blue-300 border-t-blue-700" />}
                </button>
              );
            })}
          </div>
        ) : (
          <p className="text-sm text-gray-500">No hay estanques disponibles.</p>
        )}
      </div>

      {message && <p className="text-xs text-[#E74C3C]">{message}</p>}
    </div>
  );
}
