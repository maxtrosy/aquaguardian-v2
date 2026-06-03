import { test, expect } from "@playwright/test";
import { login } from "./helpers";

/**
 * E2E smoke tests — verifican los caminos criticos de la app, no detalles de UI.
 *
 * Requiere el backend vivo en http://localhost:8000 (ver playwright.config.ts).
 * Vite se levanta automaticamente cuando el objetivo es local.
 */
test.describe("AquaGuardian smoke", () => {
  // 1) Login demo: las credenciales validas llevan al shell autenticado.
  test("login demo entra al sistema", async ({ page }) => {
    await login(page);
    // El menu de navegacion principal solo existe estando autenticado.
    await expect(page.getByRole("navigation", { name: /navegaci/i })).toBeVisible();
  });

  // 2) El dashboard carga despues del login.
  test("dashboard carga tras el login", async ({ page }) => {
    await login(page);
    // El item Dashboard del sidebar y el encabezado del area de contenido.
    await expect(
      page.getByRole("navigation", { name: /navegaci/i }).getByRole("button", { name: /dashboard/i })
    ).toBeVisible();
    await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();
  });

  // 3) Navegacion a una seccion (Alertas) desde el sidebar.
  test("navegacion a Alertas funciona", async ({ page }) => {
    await login(page);

    const nav = page.getByRole("navigation", { name: /navegaci/i });
    await nav.getByRole("button", { name: /alertas/i }).click();

    // El titulo del area de contenido refleja la seccion activa.
    await expect(page.getByRole("heading", { name: /alertas/i })).toBeVisible();
  });
});
