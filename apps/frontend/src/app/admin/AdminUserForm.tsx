import { useEffect, useState } from "react";
import { ArrowLeft, Save } from "lucide-react";

import { createUser, getUser, updateUser, type AdminUser, type UserRole } from "../../services/adminService";
import { AdminShell } from "./AdminShell";
import { ADMIN_ROLES, errorMessage, inviteStatusLabel, roleLabel } from "./adminUtils";
import { PondAssignmentEditor } from "./PondAssignmentEditor";

type AdminUserFormProps = {
  userId?: string;
  onNavigate: (path: string) => void;
};

const INVITE_STATUSES = ["active", "pending_invite", "password_reset_required", "disabled"];

export function AdminUserForm({ userId, onNavigate }: AdminUserFormProps) {
  const isEditing = Boolean(userId);
  const [user, setUser] = useState<AdminUser | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole>("viewer");
  const [inviteStatus, setInviteStatus] = useState("pending_invite");
  const [loading, setLoading] = useState(isEditing);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  const loadUser = async () => {
    if (!userId) return;
    setLoading(true);
    setMessage("");
    try {
      const found = await getUser(userId);
      setUser(found);
      setName(found.name);
      setEmail(found.email);
      setRole(found.role as UserRole);
      setInviteStatus(found.invite_status);
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo cargar el usuario."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUser();
  }, [userId]);

  const validate = () => {
    if (!name.trim()) return "El nombre es requerido.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) return "El correo no es valido.";
    if (!ADMIN_ROLES.includes(role as any)) return "El rol no es valido.";
    return "";
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const validation = validate();
    if (validation) {
      setMessage(validation);
      return;
    }

    setSaving(true);
    setMessage("");
    try {
      if (userId) {
        const updated = await updateUser(userId, {
          name: name.trim(),
          email: email.trim().toLowerCase(),
          role,
          invite_status: inviteStatus,
        });
        setUser(updated);
        setMessage("Usuario actualizado.");
      } else {
        const created = await createUser({
          name: name.trim(),
          email: email.trim().toLowerCase(),
          role,
        });
        onNavigate(`/admin/users/${encodeURIComponent(created.id)}`);
      }
    } catch (error) {
      setMessage(errorMessage(error, "No se pudo guardar el usuario."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <AdminShell
      title={isEditing ? "Editar usuario" : "Nuevo usuario"}
      description={isEditing ? "Actualiza datos, rol y estado de invitacion." : "Crea una cuenta invitada y envia el correo inicial."}
      action={
        <button
          type="button"
          onClick={() => onNavigate("/admin/users")}
          className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-gray-200 px-3 text-sm text-gray-700 hover:bg-gray-50"
        >
          <ArrowLeft className="h-4 w-4" />
          Usuarios
        </button>
      }
    >
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_360px]">
        <form onSubmit={handleSubmit} className="rounded-lg border border-gray-200 bg-white p-5 shadow-sm">
          {loading ? (
            <p className="text-sm text-gray-500">Cargando usuario...</p>
          ) : (
            <div className="space-y-4">
              <label className="block">
                <span className="mb-1 block text-sm font-medium text-gray-700">Nombre</span>
                <input
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  className="h-10 w-full rounded-lg border border-gray-200 px-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                />
              </label>
              <label className="block">
                <span className="mb-1 block text-sm font-medium text-gray-700">Correo</span>
                <input
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className="h-10 w-full rounded-lg border border-gray-200 px-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                />
              </label>
              <label className="block">
                <span className="mb-1 block text-sm font-medium text-gray-700">Rol</span>
                <select
                  value={role}
                  onChange={(event) => setRole(event.target.value as UserRole)}
                  className="h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                >
                  {ADMIN_ROLES.map((item) => (
                    <option key={item} value={item}>
                      {roleLabel(item)}
                    </option>
                  ))}
                </select>
              </label>
              {isEditing && user && (
                <div className="rounded-lg bg-gray-50 p-3">
                  <p className="text-xs font-medium uppercase tracking-wide text-gray-500">Estado de cuenta</p>
                  <p className="mt-1 text-sm font-medium text-gray-900">{user.is_active ? "Activa" : "Inactiva"}</p>
                </div>
              )}
              {isEditing && (
                <label className="block">
                  <span className="mb-1 block text-sm font-medium text-gray-700">Estado de invitacion</span>
                  <select
                    value={inviteStatus}
                    onChange={(event) => setInviteStatus(event.target.value)}
                    className="h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                  >
                    {INVITE_STATUSES.map((item) => (
                      <option key={item} value={item}>
                        {inviteStatusLabel(item)}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              {message && <p className="rounded-md bg-blue-50 px-3 py-2 text-sm text-blue-800">{message}</p>}

              <button
                type="submit"
                disabled={saving}
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-[#3FA9F5] px-4 text-sm font-medium text-white hover:bg-[#2d94de] disabled:opacity-50"
              >
                <Save className="h-4 w-4" />
                {saving ? "Guardando..." : "Guardar"}
              </button>
            </div>
          )}
        </form>

        {user && <PondAssignmentEditor user={user} onChanged={loadUser} />}
      </div>
    </AdminShell>
  );
}
