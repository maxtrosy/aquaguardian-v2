import type { AdminUser, InviteStatus } from "../../services/adminService";
import { getRoleLabel } from "../../utils/permissions";

export const ADMIN_ROLES = ["admin", "owner", "technician", "viewer"] as const;

export function roleLabel(role?: string) {
  return getRoleLabel(role);
}

export function statusLabel(user: Pick<AdminUser, "is_active" | "invite_status">) {
  if (!user.is_active) return "Inactivo";
  if (user.invite_status === "active") return "Activo";
  if (user.invite_status === "pending_invite") return "Invitacion pendiente";
  if (user.invite_status === "password_reset_required") return "Reset requerido";
  if (user.invite_status === "disabled") return "Deshabilitado";
  return user.invite_status || "Sin estado";
}

export function inviteStatusLabel(status?: InviteStatus) {
  if (status === "active") return "Activo";
  if (status === "pending_invite") return "Invitacion pendiente";
  if (status === "password_reset_required") return "Reset requerido";
  if (status === "disabled") return "Deshabilitado";
  return status || "Sin estado";
}

export function errorMessage(error: unknown, fallback = "No se pudo completar la operacion.") {
  const anyError = error as any;
  return anyError?.response?.data?.detail || anyError?.message || fallback;
}
