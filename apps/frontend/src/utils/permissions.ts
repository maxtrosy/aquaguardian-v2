/**
 * permissions.ts
 * --------------
 * Frontend role-based access helpers.
 * NOTE: The backend is the authoritative source of truth.
 * These helpers only drive UI visibility — hiding buttons/actions.
 * A 403 from the backend is still the final word.
 */

import type { AuthUser } from "../services/authService";

export type UserRole = "admin" | "owner" | "technician" | "viewer" | string;

export const ROLE_LABELS: Record<string, string> = {
  admin: "Administrador",
  owner: "Propietario",
  technician: "Técnico",
  viewer: "Visualizador",
  operator: "Operador",
  supervisor: "Supervisor",
  observer: "Observador",
};

export function getRoleLabel(role?: string): string {
  if (!role) return "Usuario";
  return ROLE_LABELS[role] ?? role;
}

// ── Role checks ───────────────────────────────────────────────────────────────

export function isAdmin(user?: AuthUser | null): boolean {
  return user?.role === "admin";
}

export function isOwner(user?: AuthUser | null): boolean {
  return user?.role === "owner";
}

export function isTechnician(user?: AuthUser | null): boolean {
  return user?.role === "technician";
}

export function isViewer(user?: AuthUser | null): boolean {
  return user?.role === "viewer";
}

export function canWrite(user?: AuthUser | null): boolean {
  return !isViewer(user);
}

// ── Action-level checks ───────────────────────────────────────────────────────

export function canCreatePond(user?: AuthUser | null): boolean {
  return isAdmin(user) || isOwner(user) || isTechnician(user);
}

export function canEditPond(user?: AuthUser | null): boolean {
  return isAdmin(user) || isOwner(user) || isTechnician(user);
}

export function canDeletePond(user?: AuthUser | null): boolean {
  return isAdmin(user);
}

export function canResolveAlert(user?: AuthUser | null): boolean {
  return canWrite(user);
}

export function canEditSettings(user?: AuthUser | null): boolean {
  return isAdmin(user) || isOwner(user) || isTechnician(user);
}

export function canViewDevices(user?: AuthUser | null): boolean {
  return true; // all authenticated users can view devices
}

export function canManageDevices(user?: AuthUser | null): boolean {
  return canWrite(user);
}
