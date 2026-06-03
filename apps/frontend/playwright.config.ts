import { defineConfig, devices } from "@playwright/test";

/**
 * Playwright config — E2E smoke tests para el frontend de AquaGuardian.
 *
 * Objetivo por defecto: LOCAL (http://localhost:5173).
 * Override con la variable de entorno E2E_BASE_URL.
 *
 * IMPORTANTE — dependencia del backend:
 *   El test de login hace una llamada real a POST /auth/login contra la API
 *   (VITE_API_URL o http://localhost:8000 por defecto). Para que los tests pasen,
 *   el backend debe estar corriendo. Levantarlo en otra terminal:
 *
 *     cd apps/api
 *     .\venv\Scripts\Activate.ps1
 *     .\scripts\run_dev_rules.ps1      # http://localhost:8000
 *
 *   El frontend (Vite) se levanta automaticamente via `webServer` cuando el
 *   objetivo es localhost (ver abajo).
 */

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:5173";
const isLocal = BASE_URL.includes("localhost") || BASE_URL.includes("127.0.0.1");

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],

  use: {
    baseURL: BASE_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
  },

  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],

  // Solo arrancamos Vite automaticamente cuando apuntamos a local.
  // (Si E2E_BASE_URL es una URL remota ya desplegada, no levantamos nada.)
  webServer: isLocal
    ? {
        command: "npm run dev",
        url: BASE_URL,
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
      }
    : undefined,
});
