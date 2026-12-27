// src/services/authService.ts
import { api } from "./api";

export type AuthUser = {
  id: string;
  name: string;
  email: string;
  role: string;
  full_name?: string | null;
  picture_url?: string | null;
  provider?: "password";
  language?: string;
  preferences_json?: Record<string, any> | null;
};

export type AuthToken = {
  token: string;
  tokenType: string;
  expiresAt: number | null;
};

export type BackendAuth = {
  access_token: string;
  token_type: string;
};

export type AuthResponse = {
  auth: BackendAuth;
  user: AuthUser;
};

const LS_KEY = "aq_auth";
const USER_KEY = "aq_user";

function normalizeUser(user: AuthUser): AuthUser {
  return {
    ...user,
    name: user.name || user.full_name || user.email,
    full_name: user.full_name ?? user.name,
    provider: user.provider ?? "password",
    language: user.language ?? "es",
    preferences_json: user.preferences_json ?? {},
  };
}

function normalizeBearer(tokenType?: string) {
  return (tokenType || "bearer").toLowerCase() === "bearer" ? "Bearer" : tokenType || "Bearer";
}

export function saveAuthToken(auth: BackendAuth | AuthToken, rememberMe: boolean) {
  const token =
    "access_token" in auth
      ? {
          token: auth.access_token,
          tokenType: normalizeBearer(auth.token_type),
          expiresAt: null,
        }
      : {
          ...auth,
          tokenType: normalizeBearer(auth.tokenType),
        };

  const payload = JSON.stringify(token);
  if (rememberMe) {
    localStorage.setItem(LS_KEY, payload);
    sessionStorage.removeItem(LS_KEY);
  } else {
    sessionStorage.setItem(LS_KEY, payload);
    localStorage.removeItem(LS_KEY);
  }
}

export function saveAuthUser(user: AuthUser, rememberMe: boolean) {
  const payload = JSON.stringify(normalizeUser(user));
  if (rememberMe) {
    localStorage.setItem(USER_KEY, payload);
    sessionStorage.removeItem(USER_KEY);
  } else {
    sessionStorage.setItem(USER_KEY, payload);
    localStorage.removeItem(USER_KEY);
  }
}

export function getAuthToken(): AuthToken | null {
  const raw = localStorage.getItem(LS_KEY) || sessionStorage.getItem(LS_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as AuthToken;
    if (!parsed?.token) return null;
    if (parsed.expiresAt && Date.now() > parsed.expiresAt) {
      clearAuth();
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function getAuthUser(): AuthUser | null {
  const raw = localStorage.getItem(USER_KEY) || sessionStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return normalizeUser(JSON.parse(raw) as AuthUser);
  } catch {
    return null;
  }
}

export function clearAuth() {
  localStorage.removeItem(LS_KEY);
  localStorage.removeItem(USER_KEY);
  sessionStorage.removeItem(LS_KEY);
  sessionStorage.removeItem(USER_KEY);
}

export function clearAuthToken() {
  localStorage.removeItem(LS_KEY);
  sessionStorage.removeItem(LS_KEY);
}

export function clearAuthUser() {
  localStorage.removeItem(USER_KEY);
  sessionStorage.removeItem(USER_KEY);
}

export function isAuthenticated() {
  return Boolean(getAuthToken()?.token && getAuthUser());
}

type Session = { auth: AuthToken; user: AuthUser };

function toSession(data: AuthResponse): Session {
  return {
    auth: {
      token: data.auth.access_token,
      tokenType: normalizeBearer(data.auth.token_type),
      expiresAt: null,
    },
    user: normalizeUser(data.user),
  };
}

export async function loginWithPassword(email: string, password: string): Promise<Session> {
  const { data } = await api.post<AuthResponse>("/auth/login", { email, password });
  return toSession(data);
}

export async function register(name: string, email: string, password: string): Promise<Session> {
  const { data } = await api.post<AuthResponse>("/auth/register", { name, email, password });
  return toSession(data);
}

export async function getMe(): Promise<AuthUser> {
  const { data } = await api.get<AuthUser>("/auth/me");
  return normalizeUser(data);
}

export async function updateMe(payload: {
  full_name?: string | null;
  language?: string | null;
  preferences_json?: Record<string, any> | null;
}): Promise<AuthUser> {
  const current = getAuthUser();
  if (!current) throw new Error("No hay usuario autenticado.");

  const updated = normalizeUser({
    ...current,
    name: payload.full_name ?? current.name,
    full_name: payload.full_name ?? current.full_name,
    language: payload.language ?? current.language,
    preferences_json: payload.preferences_json ?? current.preferences_json,
  });

  saveAuthUser(updated, Boolean(localStorage.getItem(USER_KEY)));
  return updated;
}

export async function logout(): Promise<void> {
  clearAuth();
}

export async function acceptInvite(token: string, password: string): Promise<{ ok: boolean }> {
  const { data } = await api.post<{ ok: boolean }>("/auth/accept-invite", { token, password });
  return data;
}

export async function forgotPassword(email: string): Promise<{ ok: boolean }> {
  const { data } = await api.post<{ ok: boolean }>("/auth/forgot-password", { email });
  return data;
}

export async function resetPassword(token: string, password: string): Promise<{ ok: boolean }> {
  const { data } = await api.post<{ ok: boolean }>("/auth/reset-password", { token, password });
  return data;
}

export async function changePassword(
  currentPassword: string,
  newPassword: string
): Promise<{ ok: boolean }> {
  const { data } = await api.post<{ ok: boolean; auth: BackendAuth }>("/auth/change-password", {
    current_password: currentPassword,
    new_password: newPassword,
  });
  // El cambio cierra todas las sesiones, tambien esta: se sigue con la nueva.
  saveAuthToken(data.auth, Boolean(localStorage.getItem(LS_KEY)));
  return data;
}
