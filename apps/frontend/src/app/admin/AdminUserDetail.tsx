import { useEffect, useState } from "react";
import { ArrowLeft, Edit, KeyRound, Mail, Power, PowerOff, Trash2 } from "lucide-react";

import {
  assignmentLabel,
  activateUser,
  deactivateUser,
  deleteUser,
  forcePasswordReset,
  getUser,
  resendInvite,
  type AdminUser,
} from "../../services/adminService";
import { formatDateTime } from "../../utils/date";
import { AdminShell } from "./AdminShell";
import { errorMessage, inviteStatusLabel, roleLabel, statusLabel } from "./adminUtils";
import { PondAssignmentEditor } from "./PondAssignmentEditor";

type AdminUserDetailProps = {
  userId: string;
  onNavigate: (path: string) => void;
};

export function AdminUserDetail({ userId, onNavigate }: AdminUserDetailProps) {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState("");

  const loadUser = async () => {
    setLoading(true);
    setMessage("");
    try {
      setUser(await getUser(userId));
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo cargar el usuario."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUser();
  }, [userId]);

  const runAction = async (label: string, action: () => Promise<unknown>, confirmText?: string) => {
    if (!user) return;
    if (confirmText && !window.confirm(confirmText)) return;
    setWorking(true);
    setMessage("");
    try {
      await action();
      setMessage(label);
      await loadUser();
    } catch (error) {
      setMessage(errorMessage(error));
    } finally {
      setWorking(false);
    }
  };

  return (
    <AdminShell
      title="Detalle de usuario"
      description="Informacion operativa, acciones rapidas y estanques asignados."
      action={
        <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row sm:flex-wrap">
          <button
            type="button"
            onClick={() => onNavigate("/admin/users")}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-gray-200 px-3 text-sm text-gray-700 hover:bg-gray-50"
          >
            <ArrowLeft className="h-4 w-4" />
            Usuarios
          </button>
          {user && (
            <button
              type="button"
              onClick={() => onNavigate(`/admin/users/${encodeURIComponent(user.id)}/edit`)}
            className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-[#3FA9F5] px-3 text-sm font-medium text-white hover:bg-[#2d94de]"
            >
              <Edit className="h-4 w-4" />
              Editar
            </button>
          )}
        </div>
      }
    >
      {message && <div className="rounded-lg bg-blue-50 px-4 py-3 text-sm text-blue-800">{message}</div>}

      {loading ? (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">Cargando usuario...</div>
      ) : !user ? (
        <div className="rounded-lg border border-gray-200 bg-white p-8 text-center text-sm text-gray-500">Usuario no encontrado.</div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_360px]">
          <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
            <div className="grid gap-4 sm:grid-cols-2">
              <Info label="Nombre" value={user.name} />
              <Info label="Correo" value={user.email} />
              <Info label="Rol" value={roleLabel(user.role)} />
              <Info label="Estado" value={statusLabel(user)} />
              <Info label="Invitacion" value={inviteStatusLabel(user.invite_status)} />
              <Info label="Ultimo acceso" value={formatDateTime(user.last_login_at)} />
              <Info label="Creado" value={formatDateTime(user.created_at)} />
              <Info label="Actualizado" value={formatDateTime(user.updated_at)} />
            </div>

            <div className="mt-5 grid gap-4 border-t border-gray-100 pt-4 sm:grid-cols-2">
              <ListInfo
                label="Estanques con acceso efectivo"
                values={user.effective_ponds.map((pond) =>
                  `${pond.pond_name || pond.pond_id} (${pond.access_source})`
                )}
                empty="Sin acceso efectivo registrado"
              />
              <ListInfo
                label="Asignaciones explicitas"
                values={user.pond_assignments.map(assignmentLabel)}
                empty="Sin asignaciones explicitas"
              />
            </div>

            <div className="mt-6 flex flex-col gap-2 border-t border-gray-100 pt-4 sm:flex-row sm:flex-wrap">
              <button
                type="button"
                disabled={working}
                onClick={() => runAction("Invitacion reenviada.", () => resendInvite(user.id), `Reenviar invitacion a ${user.email}?`)}
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-gray-200 px-3 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50"
              >
                <Mail className="h-4 w-4" />
                Reenviar invitacion
              </button>
              <button
                type="button"
                disabled={working}
                onClick={() => runAction("Reset enviado.", () => forcePasswordReset(user.id), `Forzar reset para ${user.email}?`)}
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-amber-200 px-3 text-sm text-amber-700 hover:bg-amber-50 disabled:opacity-50"
              >
                <KeyRound className="h-4 w-4" />
                Forzar reset
              </button>
              <button
                type="button"
                disabled={working}
                onClick={() =>
                  user.is_active
                    ? runAction("Usuario desactivado.", () => deactivateUser(user.id), `Desactivar a ${user.email}?`)
                    : runAction("Usuario activado.", () => activateUser(user.id), `Activar a ${user.email}?`)
                }
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-gray-200 px-3 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50"
              >
                {user.is_active ? <PowerOff className="h-4 w-4" /> : <Power className="h-4 w-4" />}
                {user.is_active ? "Desactivar" : "Activar"}
              </button>
              <button
                type="button"
                disabled={working}
                onClick={() =>
                  runAction(
                    "Usuario eliminado.",
                    () => deleteUser(user.id),
                    `Eliminar usuario? Esta accion no es lo mismo que deshabilitar. ${user.email} quedara marcado como deleted.`
                  )
                }
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-red-200 px-3 text-sm text-red-700 hover:bg-red-50 disabled:opacity-50"
              >
                <Trash2 className="h-4 w-4" />
                Eliminar
              </button>
            </div>
          </div>

          <div className="space-y-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-[#3FA9F5]">Asignaciones explicitas editables</p>
              <p className="mt-1 text-sm text-gray-500">Estos cambios modifican la tabla pond_assignments.</p>
            </div>
            <PondAssignmentEditor user={user} onChanged={loadUser} />
          </div>
        </div>
      )}
    </AdminShell>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-gray-50 p-3">
      <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{label}</p>
      <p className="mt-1 break-words text-sm font-medium text-gray-900">{value}</p>
    </div>
  );
}

function ListInfo({ label, values, empty }: { label: string; values: string[]; empty: string }) {
  return (
    <div className="rounded-lg bg-gray-50 p-3">
      <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{label}</p>
      {values.length ? (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {values.map((value) => (
            <span key={value} className="rounded-md bg-white px-2 py-1 text-xs text-gray-700 ring-1 ring-gray-200">
              {value}
            </span>
          ))}
        </div>
      ) : (
        <p className="mt-1 text-sm text-gray-500">{empty}</p>
      )}
    </div>
  );
}
