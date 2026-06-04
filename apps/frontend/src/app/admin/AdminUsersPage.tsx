import { Fragment, useEffect, useMemo, useState } from "react";
import {
  Edit,
  KeyRound,
  Mail,
  Plus,
  Power,
  PowerOff,
  RefreshCw,
  Search,
  Trash2,
  UserRound,
} from "lucide-react";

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
import { AdminShell } from "./AdminShell";
import { errorMessage, inviteStatusLabel, roleLabel, statusLabel } from "./adminUtils";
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
    return user.role === "technician" ? "Acceso tecnico / asignacion" : "Asignacion explicita";
  }
  return "Acceso registrado";
}

function PondsCell({ user }: { user: AdminUser }) {
  const pondIds = getEffectivePondIds(user);
  const visiblePonds = pondIds.slice(0, 3);
  const extraCount = Math.max(pondIds.length - visiblePonds.length, 0);
  const sourceLabel = getAccessSourceLabel(user);

  if (!pondIds.length) {
    return <span className="text-sm text-gray-500">Sin acceso a estanques</span>;
  }

  return (
    <div className="max-w-64 space-y-1 whitespace-normal break-words">
      <div className="flex flex-wrap gap-1">
        {visiblePonds.map((pondId) => (
          <span key={pondId} className="rounded-md bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-800 ring-1 ring-blue-100">
            {pondId}
          </span>
        ))}
        {extraCount > 0 && (
          <span className="rounded-md bg-gray-100 px-2 py-0.5 text-xs font-medium text-gray-700 ring-1 ring-gray-200">
            +{extraCount} mas
          </span>
        )}
      </div>
      {sourceLabel && <p className="text-xs leading-snug text-gray-500">{sourceLabel}</p>}
    </div>
  );
}

export function AdminUsersPage({ onNavigate }: AdminUsersPageProps) {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [expandedUserId, setExpandedUserId] = useState<string | null>(null);
  const [message, setMessage] = useState("");

  const refresh = async () => {
    setLoading(true);
    setMessage("");
    try {
      setUsers(await listUsers());
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo cargar la lista de usuarios."));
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
    setMessage("");
    try {
      await action();
      setMessage(`${label}: ${user.email}`);
      await refresh();
    } catch (error) {
      setMessage(errorMessage(error));
    } finally {
      setWorkingId(null);
    }
  };

  return (
    <AdminShell
      title="Usuarios"
      description="Gestiona invitaciones, roles, estado de cuenta y estanques asignados."
      action={
        <button
          type="button"
          onClick={() => onNavigate("/admin/users/new")}
          className="inline-flex h-10 w-full items-center justify-center gap-2 rounded-lg bg-[#3FA9F5] px-4 text-sm font-medium text-white shadow-sm hover:bg-[#2d94de] sm:w-auto"
        >
          <Plus className="h-4 w-4" />
          Nuevo usuario
        </button>
      }
    >
      <div className="rounded-lg border border-gray-200 bg-white shadow-sm">
        <div className="flex flex-col gap-3 border-b border-gray-200 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative max-w-md flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Buscar por nombre, correo, rol o estanque"
              className="h-10 w-full rounded-lg border border-gray-200 pl-9 pr-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
            />
          </div>
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="inline-flex h-10 w-full items-center justify-center gap-2 rounded-lg border border-gray-200 px-3 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 sm:w-auto"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Actualizar
          </button>
        </div>

        {message && <div className="border-b border-gray-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">{message}</div>}

        {loading ? (
          <div className="p-8 text-center text-sm text-gray-500">Cargando usuarios...</div>
        ) : filteredUsers.length === 0 ? (
          <div className="p-8 text-center text-sm text-gray-500">No hay usuarios para mostrar.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-[900px] divide-y divide-gray-200 text-sm md:min-w-full">
              <thead className="bg-gray-50">
                <tr className="text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
                  <th className="px-4 py-3">Usuario</th>
                  <th className="px-4 py-3">Rol</th>
                  <th className="px-4 py-3">Estado</th>
                  <th className="px-4 py-3">Invitacion</th>
                  <th className="px-4 py-3">Estanques</th>
                  <th className="px-4 py-3">Ultimo acceso</th>
                  <th className="px-4 py-3">Creado</th>
                  <th className="px-4 py-3 text-right">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 bg-white">
                {filteredUsers.map((user) => {
                  const busy = workingId === user.id;
                  return (
                    <Fragment key={user.id}>
                      <tr className="align-top hover:bg-gray-50">
                        <td className="px-4 py-3">
                          <button
                            type="button"
                            onClick={() => onNavigate(`/admin/users/${encodeURIComponent(user.id)}`)}
                            className="flex max-w-xs items-start gap-3 text-left"
                          >
                            <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#EAF6FF] text-[#0B2A4A]">
                              <UserRound className="h-4 w-4" />
                            </span>
                            <span className="min-w-0">
                              <span className="block font-medium text-gray-900">{user.name}</span>
                              <span className="block truncate text-xs text-gray-500">{user.email}</span>
                            </span>
                          </button>
                        </td>
                        <td className="px-4 py-3 text-gray-700">{roleLabel(user.role)}</td>
                        <td className="px-4 py-3">
                          <span
                            className={`rounded-md px-2 py-1 text-xs font-medium ${
                              user.is_active ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"
                            }`}
                          >
                            {statusLabel(user)}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-gray-700">{inviteStatusLabel(user.invite_status)}</td>
                        <td className="px-4 py-3 min-w-56 max-w-72">
                          <button
                            type="button"
                            onClick={() => setExpandedUserId(expandedUserId === user.id ? null : user.id)}
                            className="block w-full rounded-md px-1 py-1 text-left hover:bg-gray-50"
                          >
                            <PondsCell user={user} />
                          </button>
                        </td>
                        <td className="px-4 py-3 text-gray-600">{formatDateTime(user.last_login_at)}</td>
                        <td className="px-4 py-3 text-gray-600">{formatDateTime(user.created_at)}</td>
                        <td className="px-4 py-3">
                          <div className="flex justify-end gap-1">
                            <button
                              type="button"
                              onClick={() => onNavigate(`/admin/users/${encodeURIComponent(user.id)}`)}
                              className="rounded-lg p-2 text-gray-500 hover:bg-gray-100 hover:text-gray-900"
                              title="Ver detalle"
                            >
                              <Edit className="h-4 w-4" />
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() =>
                                runAction(user, "Invitacion reenviada", () => resendInvite(user.id), `Reenviar invitacion a ${user.email}?`)
                              }
                              className="rounded-lg p-2 text-gray-500 hover:bg-blue-50 hover:text-blue-700 disabled:opacity-50"
                              title="Reenviar invitacion"
                            >
                              <Mail className="h-4 w-4" />
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() =>
                                runAction(
                                  user,
                                  "Reset enviado",
                                  () => forcePasswordReset(user.id),
                                  `Forzar reset de password para ${user.email}?`
                                )
                              }
                              className="rounded-lg p-2 text-gray-500 hover:bg-amber-50 hover:text-amber-700 disabled:opacity-50"
                              title="Forzar reset de password"
                            >
                              <KeyRound className="h-4 w-4" />
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() =>
                                user.is_active
                                  ? runAction(user, "Usuario desactivado", () => deactivateUser(user.id), `Desactivar a ${user.email}?`)
                                  : runAction(user, "Usuario activado", () => activateUser(user.id), `Activar a ${user.email}?`)
                              }
                              className="rounded-lg p-2 text-gray-500 hover:bg-gray-100 hover:text-gray-900 disabled:opacity-50"
                              title={user.is_active ? "Desactivar" : "Activar"}
                            >
                              {user.is_active ? <PowerOff className="h-4 w-4" /> : <Power className="h-4 w-4" />}
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() =>
                                runAction(
                                  user,
                                  "Usuario eliminado",
                                  () => deleteUser(user.id),
                                  `Eliminar usuario? Esta accion no es lo mismo que deshabilitar. ${user.email} quedara marcado como deleted.`
                                )
                              }
                              className="rounded-lg p-2 text-gray-500 hover:bg-red-50 hover:text-red-700 disabled:opacity-50"
                              title="Eliminar/deshabilitar"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                      {expandedUserId === user.id && (
                        <tr>
                          <td colSpan={8} className="bg-gray-50 px-4 py-4">
                            <PondAssignmentEditor user={user} onChanged={refresh} compact />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AdminShell>
  );
}
