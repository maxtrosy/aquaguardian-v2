import { useEffect, useMemo, useState } from "react";
import { Link, Plus, X } from "lucide-react";

import { assignPond, assignmentLabel, assignmentPondIds, removePondAssignment, type AdminUser } from "../../services/adminService";
import { getPonds, type PondInfo } from "../../services/pondService";
import { errorMessage } from "./adminUtils";

type PondAssignmentEditorProps = {
  user: AdminUser;
  onChanged: () => void;
  compact?: boolean;
};

export function PondAssignmentEditor({ user, onChanged, compact = false }: PondAssignmentEditorProps) {
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [selectedPond, setSelectedPond] = useState("");
  const [message, setMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);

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
  const available = useMemo(() => ponds.filter((pond) => !assigned.has(pond.pond_id)), [ponds, assigned]);

  const handleAssign = async () => {
    if (!selectedPond) return;
    setIsSaving(true);
    setMessage("");
    try {
      await assignPond(user.id, selectedPond);
      setSelectedPond("");
      onChanged();
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo asignar el estanque."));
    } finally {
      setIsSaving(false);
    }
  };

  const handleRemove = async (pondId: string) => {
    if (!window.confirm(`Quitar el estanque ${pondId} de ${user.email}?`)) return;
    setIsSaving(true);
    setMessage("");
    try {
      await removePondAssignment(user.id, pondId);
      onChanged();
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

      <div className="flex flex-wrap gap-2">
        {user.pond_assignments.length ? (
          user.pond_assignments.map((assignment) => (
            <span
              key={assignment.pond_id}
              className="inline-flex items-center gap-2 rounded-md border border-blue-100 bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-800"
            >
              <Link className="h-3.5 w-3.5" />
              {assignmentLabel(assignment)}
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

      <div className="flex flex-col gap-2 sm:flex-row">
        <select
          value={selectedPond}
          onChange={(event) => setSelectedPond(event.target.value)}
          className="min-h-10 flex-1 rounded-lg border border-gray-200 bg-white px-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
        >
          <option value="">Seleccionar estanque</option>
          {available.map((pond) => (
            <option key={pond.pond_id} value={pond.pond_id}>
              {pond.pond_id} - {pond.name || "Sin nombre"}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={handleAssign}
          disabled={!selectedPond || isSaving}
          className="inline-flex min-h-10 items-center justify-center gap-2 rounded-lg bg-[#3FA9F5] px-3 text-sm font-medium text-white hover:bg-[#2d94de] disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Plus className="h-4 w-4" />
          Asignar
        </button>
      </div>

      {message && <p className="text-xs text-[#E74C3C]">{message}</p>}
    </div>
  );
}
