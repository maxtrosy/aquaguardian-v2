import { api } from "./api";

export type UserRole = "admin" | "owner" | "technician" | "viewer";
export type InviteStatus = "active" | "pending_invite" | "disabled" | "password_reset_required" | string;

export type AdminPondAssignment = {
  pond_id: string;
  pond_name?: string | null;
};

export type AdminEffectivePond = {
  pond_id: string;
  pond_name?: string | null;
  access_source: "assignment" | "owner" | "admin" | string;
};

export type AdminUser = {
  id: string;
  email: string;
  name: string;
  role: UserRole | string;
  is_active: boolean;
  invite_status: InviteStatus;
  last_login_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  pond_assignments: AdminPondAssignment[];
  effective_ponds: AdminEffectivePond[];
  invite_token?: string | null;
};

export type AdminUserCreatePayload = {
  email: string;
  name: string;
  role: UserRole;
};

export type AdminUserUpdatePayload = Partial<{
  email: string;
  name: string;
  role: UserRole;
  invite_status: InviteStatus;
}>;

export type PondAssignment = {
  id?: string | number;
  user_id: string;
  pond_id: string;
  role: string;
  created_by?: string | null;
  created_at?: string | null;
};

export type AuditLog = {
  id: string | number;
  actor_user_id?: string | null;
  action: string;
  target_type?: string | null;
  target_id?: string | null;
  metadata?: Record<string, unknown> | null;
  request_id?: string | null;
  created_at: string;
};

export type TokenActionResponse = {
  ok: boolean;
  token?: string | null;
};

function normalizeUser(user: AdminUser): AdminUser {
  const rawAssignments = Array.isArray(user.pond_assignments) ? user.pond_assignments : [];
  const rawEffectivePonds = Array.isArray(user.effective_ponds) ? user.effective_ponds : [];
  return {
    ...user,
    pond_assignments: rawAssignments
      .map((item: any) => {
        if (typeof item === "string") return { pond_id: item, pond_name: null };
        if (item?.pond_id) return { pond_id: String(item.pond_id), pond_name: item.pond_name ?? null };
        return null;
      })
      .filter((item): item is AdminPondAssignment => Boolean(item?.pond_id)),
    effective_ponds: rawEffectivePonds
      .map((item: any) => {
        if (typeof item === "string") return { pond_id: item, pond_name: null, access_source: "unknown" };
        if (item?.pond_id) {
          return {
            pond_id: String(item.pond_id),
            pond_name: item.pond_name ?? null,
            access_source: item.access_source ?? "unknown",
          };
        }
        return null;
      })
      .filter((item): item is AdminEffectivePond => Boolean(item?.pond_id)),
  };
}

export function assignmentPondIds(user: Pick<AdminUser, "pond_assignments">): string[] {
  return user.pond_assignments.map((assignment) => assignment.pond_id);
}

export function assignmentLabel(assignment: AdminPondAssignment): string {
  return assignment.pond_name ? `${assignment.pond_id} - ${assignment.pond_name}` : assignment.pond_id;
}

export async function listUsers(): Promise<AdminUser[]> {
  const { data } = await api.get<AdminUser[]>("/admin/users");
  return Array.isArray(data) ? data.map(normalizeUser) : [];
}

export async function getUser(userId: string): Promise<AdminUser> {
  const { data } = await api.get<AdminUser>(`/admin/users/${encodeURIComponent(userId)}`);
  return normalizeUser(data);
}

export async function createUser(payload: AdminUserCreatePayload): Promise<AdminUser> {
  const { data } = await api.post<AdminUser>("/admin/users", payload);
  return normalizeUser(data);
}

export async function updateUser(userId: string, payload: AdminUserUpdatePayload): Promise<AdminUser> {
  const { data } = await api.patch<AdminUser>(`/admin/users/${encodeURIComponent(userId)}`, payload);
  return normalizeUser(data);
}

export async function deleteUser(userId: string): Promise<{ ok: boolean }> {
  const { data } = await api.delete<{ ok: boolean }>(`/admin/users/${encodeURIComponent(userId)}`);
  return data;
}

export async function activateUser(userId: string): Promise<AdminUser> {
  const { data } = await api.post<AdminUser>(`/admin/users/${encodeURIComponent(userId)}/activate`);
  return normalizeUser(data);
}

export async function deactivateUser(userId: string): Promise<AdminUser> {
  const { data } = await api.post<AdminUser>(`/admin/users/${encodeURIComponent(userId)}/deactivate`);
  return normalizeUser(data);
}

export async function resendInvite(userId: string): Promise<TokenActionResponse> {
  const { data } = await api.post<TokenActionResponse>(`/admin/users/${encodeURIComponent(userId)}/resend-invite`);
  return data;
}

export async function forcePasswordReset(userId: string): Promise<TokenActionResponse> {
  const { data } = await api.post<TokenActionResponse>(
    `/admin/users/${encodeURIComponent(userId)}/force-password-reset`
  );
  return data;
}

export async function assignPond(userId: string, pondId: string, role = "technician"): Promise<PondAssignment> {
  const { data } = await api.post<PondAssignment>(`/admin/users/${encodeURIComponent(userId)}/pond-assignments`, {
    pond_id: pondId,
    role,
  });
  return data;
}

export async function removePondAssignment(userId: string, pondId: string): Promise<{ ok: boolean }> {
  const { data } = await api.delete<{ ok: boolean }>(
    `/admin/users/${encodeURIComponent(userId)}/pond-assignments/${encodeURIComponent(pondId)}`
  );
  return data;
}

export async function listAuditLogs(limit = 100): Promise<AuditLog[]> {
  const safeLimit = Math.max(1, Math.min(limit, 500));
  const { data } = await api.get<AuditLog[]>("/admin/audit", { params: { limit: safeLimit } });
  return Array.isArray(data) ? data : [];
}
