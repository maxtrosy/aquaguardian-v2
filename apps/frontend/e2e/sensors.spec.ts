import { expect, test } from "@playwright/test";
import { login } from "./helpers";

// Registra sensores y cierra alertas de verdad: solo contra la API local.
test.skip(!!process.env.E2E_BASE_URL, "crea datos en el servidor");

const API = process.env.VITE_API_URL || "http://localhost:8000";

test("sensor: se registra, su clave sirve para enviar y la lectura aparece", async ({ page, request }) => {
  const id = `e2e-nodo-${Date.now()}`;
  await login(page);
  const nav = page.getByRole("navigation", { name: /navegaci/i });
  await nav.getByRole("button", { name: /dispositivos/i }).click();

  await page.getByRole("button", { name: "Registrar sensor" }).click();
  await page.getByLabel("ID del sensor").fill(id);
  await page.getByLabel("Nombre").fill("Nodo de prueba");
  await page.getByRole("dialog").getByLabel("Estanque").selectOption("pond-001");
  await page.getByRole("dialog").getByRole("button", { name: "Registrar sensor" }).click();

  const key = await page.getByLabel("Clave", { exact: true }).inputValue();
  expect(key).toMatch(/^agd_/);
  // Un toque fuera o Escape no la cierran: no se puede volver a ver.
  await page.keyboard.press("Escape");
  await expect(page.getByLabel("Clave", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Ya la guardé" }).click();

  const row = page.getByRole("listitem").filter({ hasText: "Nodo de prueba" }).first();
  await expect(row).toContainText("Sin lecturas");

  const sent = await request.post(`${API}/edge/readings`, {
    headers: { "X-Device-Key": key },
    data: { readings: [{ temperature: 27, ph: 7.3, oxygen: 6.4, turbidity: 18, voltage: 12.8, signal_dbm: -97 }] },
  });
  expect((await sent.json()).saved).toBe(1);

  await page.reload();
  await nav.getByRole("button", { name: /dispositivos/i }).click();
  await expect(row).toContainText("En línea");
  await row.getByRole("button").first().click();
  await expect(page.getByText("-97 dBm, buena").locator("visible=true")).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Eliminar" }).locator("visible=true").click();
  await expect(page.getByRole("listitem").filter({ hasText: id })).toHaveCount(0);
  const rejected = await request.post(`${API}/edge/readings`, { headers: { "X-Device-Key": key }, data: { readings: [{ ph: 7 }] } });
  expect(rejected.status()).toBe(401);
});

test("alerta: se marca como falsa alarma y se puede corregir", async ({ page }) => {
  await login(page);
  await page.getByRole("navigation", { name: /navegaci/i }).getByRole("button", { name: /alertas/i }).click();
  const detail = page.getByRole("complementary").last();
  await page.getByLabel("Filtrar por estanque").selectOption("pond-003");
  await detail.getByRole("button", { name: "Fue una falsa alarma" }).click();
  await expect(detail.getByText("Falsa alarma", { exact: true })).toBeVisible();
  await detail.getByRole("button", { name: "Sí era un problema" }).click();
  await expect(detail.getByText("Resuelta", { exact: true })).toBeVisible();
});
