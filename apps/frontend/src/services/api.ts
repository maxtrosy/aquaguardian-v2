// src/services/api.ts
import axios from "axios";
import { clearAuth, getAuthToken } from "./authService";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  const auth = getAuthToken();
  if (auth?.token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${auth.token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    if (status === 401) {
      clearAuth();
      window.dispatchEvent(new Event("aquaguardian:auth-expired"));
    }
    if (status === 403) {
      // Dispatch event so components can show AccessDeniedMessage.
      // Do NOT auto-logout — the user is authenticated but lacks permission.
      window.dispatchEvent(
        new CustomEvent("aquaguardian:access-denied", {
          detail: {
            message:
              error?.response?.data?.detail ??
              "No tienes permisos para realizar esta acción.",
          },
        })
      );
    }
    return Promise.reject(error);
  }
);
