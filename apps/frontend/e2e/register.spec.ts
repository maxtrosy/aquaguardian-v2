import { test, expect } from "@playwright/test";

// Crea una cuenta de verdad: solo contra la API local, nunca contra un sitio desplegado.
test.skip(!!process.env.E2E_BASE_URL, "crea datos en el servidor");

test("registro: la cuenta nueva entra, no ve estanques ajenos y crea el suyo", async ({ page }) => {
  const id = Date.now();

  await page.goto("/");
  await page.getByRole("button", { name: "Crear cuenta" }).click();
  await page.getByLabel("Nombre completo").fill("Cuenta de prueba");
  await page.getByLabel("Correo electrónico").fill(`e2e-${id}@example.com`);
  await page.locator("#register-password").fill("clave-de-prueba");
  await page.locator("#register-confirm").fill("clave-de-prueba");
  await page.getByRole("button", { name: "Crear cuenta" }).click();

  await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();
  await page.getByRole("navigation", { name: /navegaci/i }).getByRole("button", { name: "Estanques" }).click();
  await expect(page.getByText("Todavía no hay estanques")).toBeVisible();

  await page.getByRole("button", { name: /nuevo estanque/i }).click();
  await page.locator("#pond-id").fill(`e2e-${id}`);
  await page.getByRole("button", { name: /crear estanque/i }).click();
  await expect(page.getByRole("listitem").filter({ hasText: `e2e-${id}` })).toBeVisible();
});

test("inicio de sesion: una clave equivocada se explica en espanol", async ({ page }) => {
  await page.goto("/");
  await page.locator('input[type="email"]').fill(`nadie-${Date.now()}@example.com`);
  await page.locator('input[autocomplete="current-password"]').fill("no-es-esta-clave");
  await page.getByRole("button", { name: /iniciar sesi/i }).click();
  await expect(page.getByText("El correo o la contraseña no coinciden.")).toBeVisible();
});
