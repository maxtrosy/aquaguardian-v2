import { useEffect, useMemo, useState } from "react";
import { getAuthUser } from "../../services/authService";
import { canCreatePond, canDeletePond } from "../../utils/permissions";
import { motion } from "motion/react";
import {
  Plus,
  Pencil,
  Trash2,
  RefreshCw,
  Search,
  X,
  Waves,
} from "lucide-react";

import {
  getPonds,
  createPond,
  updatePond,
  deletePond,
  type PondInfo,
  type PondCreateInput,
  type PondUpdateInput,
} from "../../services/pondService";
import { formatDateTime } from "../../utils/date";

type ModalMode = "create" | "edit";

function formatDate(value?: string | null) {
  return formatDateTime(value);
}

export function PondsManagerTab({
  onPondsChanged,
}: {
  onPondsChanged?: (ponds: PondInfo[]) => void;
}) {
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const [query, setQuery] = useState("");

  // Modal
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<ModalMode>("create");
  const [editId, setEditId] = useState<string | null>(null);

  // Form
  const [pondId, setPondId] = useState("");
  const [status, setStatus] = useState<PondCreateInput["status"]>("normal");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return ponds;
    return ponds.filter((p) => p.pond_id.toLowerCase().includes(q));
  }, [ponds, query]);

  const currentUser = getAuthUser();

  const load = async () => {
    try {
      setLoading(true);
      setErr(null);
      const data = await getPonds();
      setPonds(data);
      onPondsChanged?.(data);
    } catch (e: any) {
      setErr(e?.message ?? "No se pudo cargar la lista de estanques.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const resetForm = () => {
    setPondId("");
    setStatus("normal");
    setEditId(null);
  };

  const openCreate = () => {
    resetForm();
    setMode("create");
    setOpen(true);
  };

  const openEdit = (p: PondInfo) => {
    resetForm();
    setMode("edit");
    setEditId(p.pond_id);
    setPondId(p.pond_id);
    setStatus(p.operational_status ?? p.status);
    setOpen(true);
  };

  const closeModal = () => {
    setOpen(false);
    resetForm();
  };

  const submit = async () => {
    const id = pondId.trim();
    if (!id) {
      setErr("pond_id es obligatorio.");
      return;
    }

    try {
      setLoading(true);
      setErr(null);

      if (mode === "create") {
        const payload: PondCreateInput = { pond_id: id, status };
        await createPond(payload);
      } else {
        const payload: PondUpdateInput = { status };
        await updatePond(editId ?? id, payload);
      }

      closeModal();
      await load();
    } catch (e: any) {
      setErr(e?.message ?? "No se pudo guardar el estanque.");
    } finally {
      setLoading(false);
    }
  };

  const remove = async (id: string) => {
    const ok = window.confirm(`¿Eliminar el estanque "${id}"?`);
    if (!ok) return;

    try {
      setLoading(true);
      setErr(null);
      await deletePond(id);
      await load();
    } catch (e: any) {
      setErr(e?.message ?? "No se pudo eliminar el estanque.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 rounded-xl bg-slate-900 p-2 text-white">
            <Waves className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Estanques</h2>
            <p className="text-sm text-slate-500">
              Crea, edita y elimina ponds para el monitoreo.
            </p>
          </div>
        </div>

        <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
          <button
            type="button"
            onClick={() => void load()}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Recargar
          </button>

          {canCreatePond(currentUser) && (
            <button
              type="button"
              onClick={openCreate}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-3 py-2 text-sm text-white hover:bg-slate-800"
            >
              <Plus className="h-4 w-4" />
              Nuevo
            </button>
          )}
        </div>
      </div>

      {/* Search */}
      <div className="mt-4 flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2">
        <Search className="h-4 w-4 text-slate-400" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Buscar por pond_id…"
          className="w-full bg-transparent text-sm outline-none"
        />
      </div>

      {/* Error */}
      {err && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {err}
        </div>
      )}

      {/* Table */}
      <div className="mt-4 overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div className="hidden grid-cols-12 border-b border-slate-200 px-4 py-3 text-xs font-semibold text-slate-500 md:grid">
          <div className="col-span-4">pond_id</div>
          <div className="col-span-4">Última medición</div>
          <div className="col-span-2">Estado</div>
          <div className="col-span-2 text-right">Acciones</div>
        </div>

        {loading && ponds.length === 0 ? (
          <div className="px-4 py-6 text-sm text-slate-500">Cargando…</div>
        ) : filtered.length === 0 ? (
          <div className="px-4 py-6 text-sm text-slate-500">No hay estanques.</div>
        ) : (
          filtered.map((p) => {
            const healthy = p.status === "normal";
            return (
              <div
                key={p.pond_id}
                className="grid grid-cols-1 gap-3 border-b border-slate-100 px-4 py-4 text-sm last:border-b-0 hover:bg-slate-50 md:grid-cols-12 md:items-center md:gap-0 md:py-3"
              >
                <div className="font-medium text-slate-900 md:col-span-4">
                  {p.pond_id}
                </div>

                <div className="text-slate-700 md:col-span-4">
                  <span className="mb-1 block text-xs font-semibold uppercase text-slate-400 md:hidden">Ultima medicion</span>
                  {formatDate(p.last_measurement)}
                </div>

                <div className="md:col-span-2">
                  <span
                    className={[
                      "inline-flex rounded-full px-2 py-1 text-xs",
                      healthy
                        ? "bg-emerald-50 text-emerald-700"
                        : p.status === "critical"
                        ? "bg-red-50 text-red-700"
                        : "bg-amber-50 text-amber-700",
                    ].join(" ")}
                  >
                    {p.status}
                  </span>
                </div>

                <div className="flex flex-col gap-2 sm:flex-row md:col-span-2 md:justify-end">
                  <button
                    type="button"
                    onClick={() => openEdit(p)}
                    className="inline-flex min-h-9 items-center justify-center gap-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs hover:bg-slate-50"
                  >
                    <Pencil className="h-4 w-4" />
                    Editar
                  </button>

                  {canDeletePond(currentUser) && (
                    <button
                      type="button"
                      onClick={() => void remove(p.pond_id)}
                      className="inline-flex min-h-9 items-center justify-center gap-1 rounded-lg border border-red-200 bg-white px-2 py-1 text-xs text-red-700 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4" />
                      Eliminar
                    </button>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Modal */}
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <motion.div
            initial={{ opacity: 0, y: 10, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            className="w-full max-w-lg overflow-hidden rounded-2xl bg-white shadow-xl"
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  {mode === "create" ? "Nuevo estanque" : "Editar estanque"}
                </h3>
                <p className="text-xs text-slate-500">Configura pond_id y estado.</p>
              </div>

              <button
                type="button"
                onClick={closeModal}
                className="rounded-lg p-2 hover:bg-slate-100"
                aria-label="Cerrar"
              >
                <X className="h-5 w-5 text-slate-600" />
              </button>
            </div>

            <div className="space-y-4 px-5 py-4">
              <div>
                <label className="block text-xs font-semibold text-slate-600">
                  pond_id
                </label>
                <input
                  value={pondId}
                  onChange={(e) => setPondId(e.target.value)}
                  disabled={mode === "edit"}
                  placeholder="Ej: pond_001"
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:ring-4 focus:ring-slate-900/10 disabled:bg-slate-50"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-600">
                  Estado
                </label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as PondCreateInput["status"])}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:ring-4 focus:ring-slate-900/10"
                >
                  <option value="normal">Normal</option>
                  <option value="warning">Warning</option>
                  <option value="critical">Critical</option>
                  <option value="inactive">Inactivo</option>
                </select>
              </div>
            </div>

            <div className="flex flex-col justify-end gap-2 border-t border-slate-200 px-5 py-4 sm:flex-row">
              <button
                type="button"
                onClick={closeModal}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm hover:bg-slate-50"
              >
                Cancelar
              </button>

              <button
                type="button"
                onClick={() => void submit()}
                disabled={loading}
                className="rounded-xl bg-slate-900 px-4 py-2 text-sm text-white hover:bg-slate-800 disabled:opacity-60"
              >
                {mode === "create" ? "Crear" : "Guardar"}
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  );
}

