// src/services/api.ts
import axios from "axios";
import { getAuthToken } from "./authService";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  const auth = getAuthToken();
  if (auth?.token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `${auth.tokenType || "Bearer"} ${auth.token}`;
  }
  return config;
});
