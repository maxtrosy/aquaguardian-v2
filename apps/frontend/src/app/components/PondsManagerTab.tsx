import { useEffect, useMemo, useState } from "react";
import { Pencil, Plus, RefreshCw, Trash2 } from "lucide-react";

import {
  getPonds,
  createPond,
  updatePond,
  deletePond,
  type PondInfo,
  type PondCreateInput,
  type PondUpdateInput,
} from "../../services/pondService";
import { getAuthUser } from "../../services/authService";
import { formatDateTime } from "../../utils/date";
import { canCreatePond, canDeletePond } from "../../utils/permissions";
import { labelOf, toneOf } from "../../utils/states";
import { Button, Empty, Field, inputClass, Modal, Notice, Panel, SearchInput, selectClass, Skeleton, Tag } from "./kit";

type ModalMode = "create" | "edit";

export function PondsManagerTab({
  onPondsChanged,
}: {
  onPondsChanged?: (ponds: PondInfo[]) => void;
}) {
  const [ponds, setPonds] = useState<PondInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [formErr, setFormErr] = useState("");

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
    return ponds.filter((p) => `${p.name ?? ""} ${p.pond_id}`.toLowerCase().includes(q));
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
    setFormErr("");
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

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    const id = pondId.trim();
    if (!id) {
      setFormErr("Escribe un ID para el estanque.");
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
      setFormErr(e.message);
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

  const canCreate = canCreatePond(currentUser);
  const canDelete = canDeletePond(currentUser);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <SearchInput label="Buscar estanque" value={query} onChange={setQuery} placeholder="Buscar por nombre o ID" />
        <div className="flex w-full gap-2 sm:w-auto">
          <Button icon={RefreshCw} onClick={() => void load()} busy={loading && ponds.length > 0} className="flex-1 sm:flex-none">
            Actualizar
          </Button>
          {canCreate && (
            <Button variant="primary" icon={Plus} onClick={openCreate} className="flex-1 sm:flex-none">
              Nuevo estanque
            </Button>
          )}
        </div>
      </div>

      {err && <Notice tone="error">{err}</Notice>}

      <Panel flush>
        {loading && ponds.length === 0 ? (
          <Skeleton label="Cargando estanques" rows={3} />
        ) : filtered.length === 0 ? (
          <Empty
            title={query ? "Ningún estanque coincide con la búsqueda" : "Todavía no hay estanques"}
            hint={query ? "Revisa el nombre o el ID." : "Crea el primero para empezar a registrar mediciones."}
          />
        ) : (
          <>
            <div className="hidden grid-cols-[minmax(0,1fr)_12rem_9rem_15rem] gap-4 border-b border-line px-5 py-2.5 text-sm text-soft xl:grid">
              <span>Estanque</span>
              <span>Última medición</span>
              <span>Estado</span>
              <span className="sr-only">Acciones</span>
            </div>
            <ul className="divide-y divide-line">
              {filtered.map((p) => (
                <li
                  key={p.pond_id}
                  className="grid gap-x-4 gap-y-2 px-4 py-3.5 md:grid-cols-[minmax(0,1fr)_auto] md:items-center md:px-5 xl:grid-cols-[minmax(0,1fr)_12rem_9rem_15rem] xl:py-2.5"
                >
                  <div className="min-w-0">
                    <p className="break-words font-semibold text-ink">{p.name || p.pond_id}</p>
                    <p className="text-sm text-soft">
                      {p.pond_id}
                      {p.location ? `, ${p.location}` : ""}
                    </p>
                  </div>
                  <p className="text-sm text-ink md:text-right xl:text-left">
                    <span className="text-soft xl:hidden">Última medición: </span>
                    {formatDateTime(p.last_measurement)}
                  </p>
                  <Tag tone={toneOf(p.operational_status === "inactive" ? "inactive" : p.status)}>
                    {labelOf(p.operational_status === "inactive" ? "inactive" : p.status)}
                  </Tag>
                  <div className="flex gap-2 md:justify-end">
                    <Button icon={Pencil} onClick={() => openEdit(p)} className="flex-1 md:flex-none">
                      Editar
                    </Button>
                    {canDelete && (
                      <Button variant="danger" icon={Trash2} onClick={() => void remove(p.pond_id)} className="flex-1 md:flex-none">
                        Eliminar
                      </Button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </>
        )}
      </Panel>

      <Modal open={open} onClose={closeModal} title={mode === "create" ? "Nuevo estanque" : "Editar estanque"}>
        <form onSubmit={(event) => void submit(event)} className="space-y-4">
          <Field
            id="pond-id"
            label="ID del estanque"
            hint={mode === "edit" ? "El ID no se puede cambiar." : "Los dispositivos usan este ID para enviar mediciones."}
            error={formErr}
          >
            <input
              id="pond-id"
              value={pondId}
              onChange={(e) => setPondId(e.target.value)}
              disabled={mode === "edit"}
              aria-invalid={Boolean(formErr)}
              placeholder="pond-001"
              className={inputClass}
            />
          </Field>
          <Field id="pond-status" label="Estado">
            <select
              id="pond-status"
              value={status}
              onChange={(e) => setStatus(e.target.value as PondCreateInput["status"])}
              className={selectClass}
            >
              <option value="active">Activo</option>
              <option value="normal">Normal</option>
              <option value="warning">Advertencia</option>
              <option value="critical">Crítico</option>
              <option value="inactive">Inactivo</option>
            </select>
          </Field>
          <div className="flex justify-end gap-2 pt-2">
            <Button onClick={closeModal}>Cancelar</Button>
            <Button type="submit" variant="primary" busy={loading}>
              {mode === "create" ? "Crear estanque" : "Guardar cambios"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
