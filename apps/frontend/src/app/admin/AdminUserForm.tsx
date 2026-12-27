import { useEffect, useState } from "react";
import { ArrowLeft, Save } from "lucide-react";

import { createUser, getUser, updateUser, type AdminUser, type UserRole } from "../../services/adminService";
import { Button, Field, inputClass, Notice, Panel, selectClass, Skeleton } from "../components/kit";
import { AdminShell } from "./AdminShell";
import { ADMIN_ROLES, errorMessage, roleLabel, statusLabel } from "./adminUtils";
import { PondAssignmentEditor } from "./PondAssignmentEditor";

type AdminUserFormProps = {
  userId?: string;
  onNavigate: (path: string) => void;
};

export function AdminUserForm({ userId, onNavigate }: AdminUserFormProps) {
  const isEditing = Boolean(userId);
  const [user, setUser] = useState<AdminUser | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole>("viewer");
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
    if (!name.trim()) return "Escribe el nombre.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) return "Revisa el correo: falta el formato nombre@dominio.com.";
    if (!ADMIN_ROLES.includes(role as any)) return "Elige un rol.";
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
      description={isEditing ? "Datos y rol." : "Se crea la cuenta y se envía la invitación por correo."}
      action={
        <Button icon={ArrowLeft} onClick={() => onNavigate("/admin/users")}>
          Volver a usuarios
        </Button>
      }
    >
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
        <Panel>
          {loading ? (
            <Skeleton label="Cargando usuario" />
          ) : (
            <form onSubmit={handleSubmit} noValidate className="max-w-md space-y-4">
              <Field id="user-name" label="Nombre">
                <input id="user-name" value={name} onChange={(event) => setName(event.target.value)} className={inputClass} />
              </Field>
              <Field id="user-email" label="Correo electrónico">
                <input
                  id="user-email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className={inputClass}
                />
              </Field>
              <Field id="user-role" label="Rol">
                <select id="user-role" value={role} onChange={(event) => setRole(event.target.value as UserRole)} className={selectClass}>
                  {ADMIN_ROLES.map((item) => (
                    <option key={item} value={item}>
                      {roleLabel(item)}
                    </option>
                  ))}
                </select>
              </Field>
              {user && (
                <p className="text-sm text-soft">
                  Estado: {statusLabel(user).toLowerCase()}. Para activar, desactivar o reenviar la invitación, abre el
                  detalle del usuario.
                </p>
              )}
              {message && <Notice tone={message === "Usuario actualizado." ? "ok" : "error"}>{message}</Notice>}
              <Button type="submit" variant="primary" icon={Save} busy={saving}>
                {isEditing ? "Guardar cambios" : "Crear e invitar"}
              </Button>
            </form>
          )}
        </Panel>

        {user && (
          <Panel title="Estanques asignados">
            <PondAssignmentEditor user={user} onChanged={loadUser} />
          </Panel>
        )}
      </div>
    </AdminShell>
  );
}
