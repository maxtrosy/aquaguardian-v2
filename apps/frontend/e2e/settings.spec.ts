import { test, expect } from "@playwright/test";
import { login } from "./helpers";

/**
 * E2E: la pantalla de Configuracion guarda y persiste umbrales.
 *
 * Requiere el backend vivo en http://localhost:8000 (ver playwright.config.ts).
 * Edita la configuracion GENERAL (scope por defecto), guarda y verifica que el
 * valor persiste tras recargar la pagina.
 */
test("configuracion: guardar pH maximo persiste tras recargar", async ({ page }) => {
  await login(page);

  const nav = page.getByRole("navigation", { name: /navegaci/i });

  async function openSettings() {
    await nav.getByRole("button", { name: /configuraci/i }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Configuración" })).toBeVisible();
    // Se puede editar cuando ya llegaron los valores guardados.
    await expect(page.getByTestId("save-settings")).toBeEnabled();
  }

  await openSettings();

  const phMax = page.getByTestId("ph-max");
  const target = 7.8;

  await phMax.evaluate((node, value) => {
    const input = node as HTMLInputElement;
    const nativeValueSetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
    nativeValueSetter?.call(input, String(value));
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
  }, target);
  await expect(page.getByTestId("ph-max-value")).toHaveText(target.toFixed(1));

  await page.getByTestId("save-settings").click();
  await expect(page.getByText(/configuración guardada/i)).toBeVisible();

  // Recargar: la sesion sobrevive (sessionStorage) y el valor debe persistir.
  await page.reload();
  await openSettings();

  const persisted = Number(await page.getByTestId("ph-max").inputValue());
  expect(Math.abs(persisted - target)).toBeLessThan(0.05);
});
