import { test, expect } from "@playwright/test";
import { login } from "./helpers";

/**
 * E2E: la pantalla de Configuración guarda y persiste umbrales.
 *
 * Requiere el backend vivo en http://localhost:8000 (ver playwright.config.ts).
 * Edita la configuración GENERAL (scope por defecto), guarda y verifica que el
 * valor persiste tras recargar la página.
 */
test("configuración: guardar pH máximo persiste tras recargar", async ({ page }) => {
  await login(page);

  const nav = page.getByRole("navigation", { name: /navegaci/i });

  async function openSettings() {
    await nav.getByRole("button", { name: /configuraci/i }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Configuración" })).toBeVisible();
    await expect(page.getByTestId("save-settings")).toBeVisible();
  }

  await openSettings();

  // Mover el slider de pH máximo de forma determinista: Home -> mínimo (7.0),
  // luego +8 pasos de 0.1 -> 7.8 (distinto del default 8.5). El teclado dispara
  // el onChange de React, a diferencia de fill() sobre un input[type=range].
  const phMax = page.getByTestId("ph-max");
  const target = 7.8;
  await phMax.focus();
  await phMax.press("Home");
  for (let i = 0; i < 8; i++) await phMax.press("ArrowRight");
  await expect(page.getByTestId("ph-max-value")).toHaveText("7.8");

  await page.getByTestId("save-settings").click();
  await expect(page.getByText(/configuración guardada/i)).toBeVisible();

  // Recargar: la sesión sobrevive (sessionStorage) y el valor debe persistir.
  await page.reload();
  await openSettings();

  const persisted = Number(await page.getByTestId("ph-max").inputValue());
  expect(Math.abs(persisted - target)).toBeLessThan(0.05);
});
