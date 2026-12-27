// src/services/api.ts
import axios from "axios";
import { describeApiError } from "../utils/apiErrors";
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
    // Las pantallas muestran `detail` o `message`: desde aqui ambos llegan en espanol.
    const text = describeApiError(error);
    error.message = text;
    if (error.response?.data && typeof error.response.data === "object") error.response.data.detail = text;

    // En el inicio de sesion un 401 solo significa que la clave no coincide.
    if (error.response?.status === 401 && error.config?.url !== "/auth/login") {
      clearAuth();
      window.dispatchEvent(new Event("aquaguardian:auth-expired"));
    }
    return Promise.reject(error);
  }
);
