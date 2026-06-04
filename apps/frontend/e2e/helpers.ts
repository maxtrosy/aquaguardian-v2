import { expect, type Page } from "@playwright/test";

/**
 * Credenciales para los E2E. Se leen de variables de entorno y caen a las
 * credenciales demo SOLO porque ya estan documentadas publicamente en
 * ENTREGABLES.md / README.md (no son secretos reales de produccion).
 *
 *   E2E_EMAIL, E2E_PASSWORD  -> sobrescriben los valores demo.
 */
export const E2E_EMAIL = process.env.E2E_EMAIL || "admin@aquaguardian.com";
export const E2E_PASSWORD = process.env.E2E_PASSWORD || "aquaguardian123";

/**
 * Hace login en la app y espera a que el shell autenticado este visible.
 *
 * Selectores resilientes a propostito:
 *  - input por `type="email"` y por `autocomplete="current-password"`
 *    (estables aunque cambie el texto del label o el placeholder).
 *  - boton de submit por rol + nombre accesible (regex, case-insensitive).
 *  - confirmacion via la region de navegacion principal (aria-label), no por
 *    textos de contenido que puedan cambiar.
 */
export async function login(page: Page): Promise<void> {
  await page.goto("/");

  await page.locator('input[type="email"]').fill(E2E_EMAIL);
  await page.locator('input[autocomplete="current-password"]').fill(E2E_PASSWORD);
  await page.getByRole("button", { name: /iniciar sesi/i }).click();

  // Desktop muestra la navegacion; mobile muestra primero el boton de menu.
  await expect(
    page.getByRole("navigation", { name: /navegaci/i }).or(page.getByRole("button", { name: /abrir menu/i }))
  ).toBeVisible();
}
