import type { AdminUser, InviteStatus } from "../../services/adminService";
import { getRoleLabel } from "../../utils/permissions";

export const ADMIN_ROLES = ["admin", "owner", "technician", "viewer"] as const;

export function roleLabel(role?: string) {
  return getRoleLabel(role);
}

export function statusLabel(user: Pick<AdminUser, "is_active" | "invite_status">) {
  if (!user.is_active) return "Inactivo";
  if (user.invite_status === "active") return "Activo";
  if (user.invite_status === "pending_invite") return "Invitación pendiente";
  if (user.invite_status === "password_reset_required") return "Debe cambiar la contraseña";
  if (user.invite_status === "disabled") return "Deshabilitado";
  return user.invite_status || "Sin estado";
}

export function inviteStatusLabel(status?: InviteStatus) {
  if (status === "active") return "Activo";
  if (status === "pending_invite") return "Invitación pendiente";
  if (status === "password_reset_required") return "Debe cambiar la contraseña";
  if (status === "disabled") return "Deshabilitado";
  if (status === "deleted") return "Eliminado";
  return status || "Sin estado";
}

/** Nombres de las acciones que registra la API (admin_service.py). */
const AUDIT_ACTIONS: Record<string, string> = {
  admin_create_user: "Creó un usuario",
  admin_update_user: "Editó un usuario",
  admin_activate_user: "Activó un usuario",
  admin_deactivate_user: "Desactivó un usuario",
  admin_delete_user: "Eliminó un usuario",
  admin_resend_invite: "Reenvió una invitación",
  admin_force_password_reset: "Pidió un cambio de contraseña",
  admin_assign_pond: "Asignó un estanque",
  admin_remove_pond_assignment: "Quitó un estanque asignado",
  admin_delete_pond: "Eliminó un estanque",
  create_device: "Registró un sensor",
  update_device: "Editó un sensor",
  delete_device: "Eliminó un sensor",
  change_device_key: "Cambió la clave de un sensor",
  revoke_device_key: "Quitó la clave de un sensor",
  user_register: "Creó su cuenta",
  user_accept_invite: "Aceptó su invitación",
  user_reset_password: "Restableció su contraseña",
  user_change_password: "Cambió su contraseña",
};

export function auditActionLabel(action: string) {
  return AUDIT_ACTIONS[action] ?? action;
}

export function auditTargetLabel(type?: string | null, id?: string | null) {
  if (!id) return "";
  if (type === "pond_assignment") {
    const [userId, pondId] = id.split(":");
    return `usuario ${userId}, estanque ${pondId}`;
  }
  if (type === "user") return `usuario ${id}`;
  if (type === "device") return `sensor ${id}`;
  return type === "pond" ? `estanque ${id}` : `${type ?? ""} ${id}`.trim();
}

export function errorMessage(error: unknown, fallback = "No se pudo completar la operación.") {
  const anyError = error as any;
  return anyError?.response?.data?.detail || anyError?.message || fallback;
}
