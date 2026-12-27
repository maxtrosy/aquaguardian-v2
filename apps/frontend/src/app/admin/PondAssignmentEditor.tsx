import { useEffect, useMemo, useState } from "react";
import { LoaderCircle } from "lucide-react";

import { assignPond, assignmentPondIds, removePondAssignment, type AdminUser } from "../../services/adminService";
import { getPonds, type PondInfo } from "../../services/pondService";
import { Notice } from "../components/kit";
import { errorMessage } from "./adminUtils";

type PondAssignmentEditorProps = {
  user: AdminUser;
  onChanged: () => void | Promise<void>;
};

export function PondAssignmentEditor({ user, onChanged }: PondAssignmentEditorProps) {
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
    setMessage("");
    if (!checked && !window.confirm(`¿Quitar el estanque ${pondId} de ${user.email}?`)) return;
    setIsSaving(true);
    setSavingPondId(pondId);
    try {
      if (checked) {
        await assignPond(user.id, pondId);
      } else {
        await removePondAssignment(user.id, pondId);
      }
      await refreshAfterChange();
    } catch (error) {
      setMessage(errorMessage(error, checked ? "No se pudo asignar el estanque." : "No se pudo quitar la asignación."));
    } finally {
      setIsSaving(false);
      setSavingPondId(null);
    }
  };

  return (
    <div className="space-y-2">
      <p className="text-sm text-soft">Marca los estanques que esta persona puede ver además de los que ya tiene por su rol.</p>
      {ponds.length ? (
        <ul className="divide-y divide-line">
          {ponds.map((pond) => (
            <li key={pond.pond_id}>
              <label className="flex min-h-11 cursor-pointer items-center gap-3 py-1.5">
                {savingPondId === pond.pond_id ? (
                  <LoaderCircle className="h-5 w-5 shrink-0 animate-spin text-action" aria-hidden="true" />
                ) : (
                  <input
                    type="checkbox"
                    checked={assigned.has(pond.pond_id)}
                    disabled={isSaving}
                    onChange={(event) => void handleToggle(pond.pond_id, event.target.checked)}
                    className="h-5 w-5 shrink-0"
                  />
                )}
                <span className="min-w-0">
                  <span className="block truncate text-sm font-semibold text-ink">{pond.name || pond.pond_id}</span>
                  <span className="block truncate text-sm text-soft">{pond.pond_id}</span>
                </span>
              </label>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-ink">No hay estanques disponibles.</p>
      )}
      {message && <Notice tone="error">{message}</Notice>}
    </div>
  );
}
