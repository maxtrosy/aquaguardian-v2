// src/services/authService.ts
import { api } from "./api";

export type AuthUser = {
  id: number;
  email: string;
  full_name?: string | null;
  picture_url?: string | null;
  provider: string; // "google" | "password"
  role: string;     // "operator" | "admin" ...
  language: string; // "es" ...
  preferences_json?: Record<string, any> | null;
};

export type AuthToken = {
  token: string;
  tokenType: string;     // "Bearer"
  expiresAt: number | null; // timestamp ms
};

const LS_KEY = "aq_auth";
const USER_KEY = "aq_user";
const REMEMBER_KEY = "aq_auth_remember";

/** Guarda token en localStorage (remember) o sessionStorage (no remember) */
export function saveAuthToken(auth: AuthToken, remember: boolean) {
  const payload = JSON.stringify(auth);
  if (remember) {
    localStorage.setItem(LS_KEY, payload);
    sessionStorage.removeItem(LS_KEY);
  } else {
    sessionStorage.setItem(LS_KEY, payload);
    localStorage.removeItem(LS_KEY);
  }
}

export function getAuthToken(): AuthToken | null {
  const raw = sessionStorage.getItem(LS_KEY) || localStorage.getItem(LS_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as AuthToken;
    if (!parsed?.token) return null;

    if (parsed.expiresAt && Date.now() > parsed.expiresAt) {
      clearAuthToken();
      clearAuthUser();
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function clearAuthToken() {
  localStorage.removeItem(LS_KEY);
  sessionStorage.removeItem(LS_KEY);
}

export function saveAuthUser(user: AuthUser, remember: boolean) {
  const payload = JSON.stringify(user);
  // mismo criterio de remember
  if (remember) {
    localStorage.setItem(USER_KEY, payload);
    sessionStorage.removeItem(USER_KEY);
  } else {
    sessionStorage.setItem(USER_KEY, payload);
    localStorage.removeItem(USER_KEY);
  }
}

export function getAuthUser(): AuthUser | null {
  const raw = sessionStorage.getItem(USER_KEY) || localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function clearAuthUser() {
  localStorage.removeItem(USER_KEY);
  sessionStorage.removeItem(USER_KEY);
}

export function consumeRememberChoice(): boolean | null {
  const raw = sessionStorage.getItem(REMEMBER_KEY);
  if (raw === null) return null;
  sessionStorage.removeItem(REMEMBER_KEY);
  return raw === "1";
}

function normalizeBearer(tokenType?: string) {
  const t = (tokenType || "bearer").toLowerCase();
  return t === "bearer" ? "Bearer" : tokenType || "Bearer";
}

/** Login: POST /auth/login  (tu backend devuelve {access_token, token_type, user}) */
export async function loginWithPassword(
  email: string,
  password: string
): Promise<{ auth: AuthToken; user: AuthUser }> {
  const { data } = await api.post<{
    access_token: string;
    token_type?: string;
    expires_in?: number; // tu backend no lo manda, ok
    user: AuthUser;
  }>("/auth/login", { email, password });

  const token = data.access_token;
  if (!token) throw new Error("El backend no devolvió access_token.");

  const tokenType = normalizeBearer(data.token_type);
  const expiresAt = data.expires_in ? Date.now() + data.expires_in * 1000 : null;

  return { auth: { token, tokenType, expiresAt }, user: data.user };
}

/** ✅ Google GIS: POST /auth/google con { id_token } */
export async function loginWithGoogleIdToken(
  idToken: string
): Promise<{ auth: AuthToken; user: AuthUser }> {
  const { data } = await api.post<{
    access_token: string;
    token_type?: string;
    expires_in?: number;
    user: AuthUser;
  }>("/auth/google", { id_token: idToken });

  const token = data.access_token;
  if (!token) throw new Error("El backend no devolvió access_token.");

  const tokenType = normalizeBearer(data.token_type);
  const expiresAt = data.expires_in ? Date.now() + data.expires_in * 1000 : null;

  return { auth: { token, tokenType, expiresAt }, user: data.user };
}

/** GET /auth/me (para refrescar user real del token) */
export async function getMe(): Promise<AuthUser> {
  const { data } = await api.get<AuthUser>("/auth/me");
  return data;
}

/** PUT /auth/me */
export async function updateMe(payload: {
  full_name?: string | null;
  language?: string | null;
  preferences_json?: Record<string, any> | null;
}): Promise<AuthUser> {
  const { data } = await api.put<AuthUser>("/auth/me", payload);
  return data;
}

/** POST /auth/logout */
export async function logout(): Promise<void> {
  try {
    await api.post("/auth/logout");
  } finally {
    clearAuthToken();
    clearAuthUser();
  }
}
