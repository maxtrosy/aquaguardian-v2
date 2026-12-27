import { useEffect, useState } from "react";
import { ArrowLeft, KeyRound, Mail, Pencil, Power, PowerOff, Trash2 } from "lucide-react";

import {
  activateUser,
  deactivateUser,
  deleteUser,
  forcePasswordReset,
  getUser,
  resendInvite,
  type AdminUser,
} from "../../services/adminService";
import { formatDateTime } from "../../utils/date";
import { Button, Empty, Facts, Notice, Panel, Skeleton } from "../components/kit";
import { AdminShell } from "./AdminShell";
import { errorMessage, inviteStatusLabel, roleLabel, statusLabel } from "./adminUtils";
import { PondAssignmentEditor } from "./PondAssignmentEditor";

type AdminUserDetailProps = {
  userId: string;
  onNavigate: (path: string) => void;
};

const ACCESS_LABELS: Record<string, string> = {
  admin: "por ser administrador",
  owner: "propietario",
  assignment: "asignado",
};

export function AdminUserDetail({ userId, onNavigate }: AdminUserDetailProps) {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState<{ tone: "ok" | "error"; text: string } | null>(null);

  const loadUser = async () => {
    setLoading(true);
    setMessage(null);
    try {
      setUser(await getUser(userId));
    } catch (error) {
      setMessage({ tone: "error", text: errorMessage(error, "No se pudo cargar el usuario.") });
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
    setMessage(null);
    try {
      await action();
      await loadUser();
      setMessage({ tone: "ok", text: label });
    } catch (error) {
      setMessage({ tone: "error", text: errorMessage(error) });
    } finally {
      setWorking(false);
    }
  };

  return (
    <AdminShell
      title={user?.name ?? "Detalle de usuario"}
      description={user?.email}
      action={
        <div className="flex flex-wrap gap-2">
          <Button icon={ArrowLeft} onClick={() => onNavigate("/admin/users")}>
            Volver a usuarios
          </Button>
          {user && (
            <Button
              variant="primary"
              icon={Pencil}
              onClick={() => onNavigate(`/admin/users/${encodeURIComponent(user.id)}/edit`)}
            >
              Editar
            </Button>
          )}
        </div>
      }
    >
      {message && (
        <Notice tone={message.tone} onClose={() => setMessage(null)}>
          {message.text}
        </Notice>
      )}

      {loading && !user ? (
        <Panel flush>
          <Skeleton label="Cargando usuario" />
        </Panel>
      ) : !user ? (
        <Panel flush>
          <Empty title="Este usuario no existe" hint="Puede que lo hayan eliminado. Vuelve a la lista para buscarlo." />
        </Panel>
      ) : (
        <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
          <Panel title="Cuenta">
            <Facts
              items={[
                { label: "Rol", value: roleLabel(user.role) },
                { label: "Estado", value: statusLabel(user) },
                { label: "Invitación", value: inviteStatusLabel(user.invite_status) },
                { label: "Último acceso", value: formatDateTime(user.last_login_at) },
                { label: "Creada", value: formatDateTime(user.created_at) },
                { label: "Actualizada", value: formatDateTime(user.updated_at) },
                {
                  label: "Estanques a los que accede",
                  value:
                    user.effective_ponds
                      .map((pond) => `${pond.pond_name || pond.pond_id} (${ACCESS_LABELS[pond.access_source] ?? pond.access_source})`)
                      .join(", ") || "Ninguno",
                },
              ]}
            />

            <div className="mt-5 flex flex-wrap gap-2">
              <Button
                icon={Mail}
                disabled={working}
                onClick={() => runAction("Invitación reenviada.", () => resendInvite(user.id), `¿Reenviar la invitación a ${user.email}?`)}
              >
                Reenviar invitación
              </Button>
              <Button
                icon={KeyRound}
                disabled={working}
                onClick={() =>
                  runAction(
                    "Cambio de contraseña solicitado.",
                    () => forcePasswordReset(user.id),
                    `¿Obligar a ${user.email} a cambiar su contraseña?`
                  )
                }
              >
                Pedir cambio de contraseña
              </Button>
              <Button
                icon={user.is_active ? PowerOff : Power}
                disabled={working}
                onClick={() =>
                  user.is_active
                    ? runAction("Usuario desactivado.", () => deactivateUser(user.id), `¿Desactivar a ${user.email}?`)
                    : runAction("Usuario activado.", () => activateUser(user.id), `¿Activar a ${user.email}?`)
                }
              >
                {user.is_active ? "Desactivar" : "Activar"}
              </Button>
              <Button
                variant="danger"
                icon={Trash2}
                disabled={working}
                onClick={() =>
                  runAction(
                    "Usuario eliminado.",
                    () => deleteUser(user.id),
                    `¿Eliminar a ${user.email}? No es lo mismo que desactivar: la cuenta queda marcada como eliminada.`
                  )
                }
              >
                Eliminar
              </Button>
            </div>
          </Panel>

          <Panel title="Estanques asignados">
            <PondAssignmentEditor user={user} onChanged={loadUser} />
          </Panel>
        </div>
      )}
    </AdminShell>
  );
}
