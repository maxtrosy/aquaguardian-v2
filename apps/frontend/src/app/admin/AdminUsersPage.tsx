import { useEffect, useMemo, useState } from "react";
import { Eye, KeyRound, Mail, Plus, Power, PowerOff, RefreshCw, Trash2 } from "lucide-react";

import {
  activateUser,
  assignmentLabel,
  deactivateUser,
  deleteUser,
  forcePasswordReset,
  listUsers,
  resendInvite,
  type AdminEffectivePond,
  type AdminUser,
} from "../../services/adminService";
import { formatDateTime } from "../../utils/date";
import { Button, Empty, IconButton, Notice, Panel, SearchInput, Skeleton, Tag } from "../components/kit";
import { AdminShell } from "./AdminShell";
import { errorMessage, roleLabel, statusLabel } from "./adminUtils";
import { PondAssignmentEditor } from "./PondAssignmentEditor";

type AdminUsersPageProps = {
  onNavigate: (path: string) => void;
};

function getEffectivePondIds(user: AdminUser): string[] {
  return user.effective_ponds.map((pond) => pond.pond_id);
}

function getAccessSourceLabel(user: AdminUser): string {
  const sources = new Set(user.effective_ponds.map((pond) => pond.access_source));
  if (!user.effective_ponds.length) return "";
  if (sources.size > 1) return "Acceso mixto";
  const source = user.effective_ponds[0]?.access_source;
  if (source === "admin") return "Acceso total de administrador";
  if (source === "owner") return "Acceso por propiedad";
  if (source === "assignment") {
    return user.role === "technician" ? "Acceso técnico por asignación" : "Asignación directa";
  }
  return "Acceso registrado";
}

const ROW = "xl:grid-cols-[minmax(0,1.3fr)_8.5rem_9.5rem_minmax(0,1fr)_14.5rem]";

export function AdminUsersPage({ onNavigate }: AdminUsersPageProps) {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [expandedUserId, setExpandedUserId] = useState<string | null>(null);
  const [message, setMessage] = useState<{ tone: "ok" | "error"; text: string } | null>(null);

  const refresh = async () => {
    setLoading(true);
    setMessage(null);
    try {
      setUsers(await listUsers());
    } catch (error) {
      setMessage({ tone: "error", text: errorMessage(error, "No se pudo cargar la lista de usuarios.") });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refresh();
  }, []);

  const filteredUsers = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return users;
    return users.filter((user) =>
      [
        user.name,
        user.email,
        user.role,
        user.invite_status,
        ...user.pond_assignments.map(assignmentLabel),
        ...user.effective_ponds.map((pond: AdminEffectivePond) => `${pond.pond_id} ${pond.pond_name ?? ""} ${pond.access_source}`),
      ]
        .join(" ")
        .toLowerCase()
        .includes(term)
    );
  }, [query, users]);

  const runAction = async (user: AdminUser, label: string, action: () => Promise<unknown>, confirmText?: string) => {
    if (confirmText && !window.confirm(confirmText)) return;
    setWorkingId(user.id);
    setMessage(null);
    try {
      await action();
      await refresh();
      setMessage({ tone: "ok", text: `${label}: ${user.email}` });
    } catch (error) {
      setMessage({ tone: "error", text: errorMessage(error) });
    } finally {
      setWorkingId(null);
    }
  };

  return (
    <AdminShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <SearchInput label="Buscar usuario" value={query} onChange={setQuery} placeholder="Buscar por nombre, correo o rol" />
        <div className="flex w-full gap-2 sm:w-auto">
          <Button icon={RefreshCw} onClick={refresh} busy={loading} className="flex-1 sm:flex-none">
            Actualizar
          </Button>
          <Button variant="primary" icon={Plus} onClick={() => onNavigate("/admin/users/new")} className="flex-1 sm:flex-none">
            Nuevo usuario
          </Button>
        </div>
      </div>

      {message && (
        <Notice tone={message.tone} onClose={() => setMessage(null)}>
          {message.text}
        </Notice>
      )}

      <Panel flush>
        {loading && !users.length ? (
          <Skeleton label="Cargando usuarios" />
        ) : filteredUsers.length === 0 ? (
          <Empty
            title={query ? "Ningún usuario coincide con la búsqueda" : "Todavía no hay usuarios"}
            hint={query ? "Revisa el nombre o el correo." : "Invita a la primera persona con Nuevo usuario."}
          />
        ) : (
          <>
            <div className={`hidden gap-4 border-b border-line px-5 py-2.5 text-sm text-soft xl:grid ${ROW}`}>
              <span>Usuario</span>
              <span>Rol</span>
              <span>Estado</span>
              <span>Estanques</span>
              <span className="sr-only">Acciones</span>
            </div>
            <ul className="divide-y divide-line">
              {filteredUsers.map((user) => {
                const busy = workingId === user.id;
                const pondIds = getEffectivePondIds(user);
                const expanded = expandedUserId === user.id;
                return (
                  <li key={user.id}>
                    <div className={`grid gap-x-4 gap-y-2.5 px-4 py-3.5 md:px-5 xl:items-center ${ROW}`}>
                      <div className="min-w-0">
                        <p className="truncate font-semibold text-ink">{user.name}</p>
                        <p className="truncate text-sm text-soft">{user.email}</p>
                        <p className="text-sm text-soft">
                          {user.last_login_at ? `Último acceso: ${formatDateTime(user.last_login_at)}` : "Sin accesos registrados"}
                        </p>
                      </div>
                      <div className="flex items-center gap-3 xl:contents">
                        <span className="text-sm text-ink">{roleLabel(user.role)}</span>
                        <Tag tone={!user.is_active ? "off" : user.invite_status === "active" ? "ok" : "warn"}>
                          {statusLabel(user)}
                        </Tag>
                      </div>
                      <div className="min-w-0 text-sm">
                        <p className="break-words text-ink">
                          {pondIds.length
                            ? `${pondIds.slice(0, 3).map((id) => id.replace("-", "\u2011")).join(", ")}${pondIds.length > 3 ? ` y ${pondIds.length - 3} más` : ""}`
                            : "Sin acceso a estanques"}
                        </p>
                        <p className="text-soft">{getAccessSourceLabel(user)}</p>
                        <button
                          type="button"
                          aria-expanded={expanded}
                          onClick={() => setExpandedUserId(expanded ? null : user.id)}
                          className="min-h-11 font-semibold text-action underline-offset-4 hover:underline xl:min-h-7"
                        >
                          {expanded ? "Cerrar asignación" : "Asignar estanques"}
                        </button>
                      </div>
                      <div className="-ml-2.5 flex xl:ml-0 xl:justify-end">
                        <IconButton
                          label={`Ver detalle de ${user.name}`}
                          icon={Eye}
                          onClick={() => onNavigate(`/admin/users/${encodeURIComponent(user.id)}`)}
                        />
                        <IconButton
                          label="Reenviar invitación"
                          icon={Mail}
                          disabled={busy}
                          onClick={() =>
                            runAction(user, "Invitación reenviada", () => resendInvite(user.id), `¿Reenviar la invitación a ${user.email}?`)
                          }
                        />
                        <IconButton
                          label="Pedir cambio de contraseña"
                          icon={KeyRound}
                          disabled={busy}
                          onClick={() =>
                            runAction(
                              user,
                              "Cambio de contraseña solicitado",
                              () => forcePasswordReset(user.id),
                              `¿Obligar a ${user.email} a cambiar su contraseña?`
                            )
                          }
                        />
                        <IconButton
                          label={user.is_active ? "Desactivar" : "Activar"}
                          icon={user.is_active ? PowerOff : Power}
                          disabled={busy}
                          onClick={() =>
                            user.is_active
                              ? runAction(user, "Usuario desactivado", () => deactivateUser(user.id), `¿Desactivar a ${user.email}?`)
                              : runAction(user, "Usuario activado", () => activateUser(user.id), `¿Activar a ${user.email}?`)
                          }
                        />
                        <IconButton
                          label="Eliminar"
                          icon={Trash2}
                          danger
                          disabled={busy}
                          onClick={() =>
                            runAction(
                              user,
                              "Usuario eliminado",
                              () => deleteUser(user.id),
                              `¿Eliminar a ${user.email}? No es lo mismo que desactivar: la cuenta queda marcada como eliminada.`
                            )
                          }
                        />
                      </div>
                    </div>
                    {expanded && (
                      <div className="border-t border-line bg-ground px-4 py-4 md:px-5">
                        <PondAssignmentEditor user={user} onChanged={refresh} />
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </Panel>
    </AdminShell>
  );
}
