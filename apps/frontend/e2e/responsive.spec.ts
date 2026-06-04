import { expect, test, type Page } from "@playwright/test";
import { login } from "./helpers";

async function useMobileViewport(page: Page) {
  await page.setViewportSize({ width: 390, height: 844 });
}

async function expectNoHorizontalOverflow(page: Page) {
  const metrics = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
  }));
  expect(metrics.scrollWidth).toBeLessThanOrEqual(metrics.innerWidth + 2);
}

async function openMobileMenu(page: Page) {
  await page.getByRole("button", { name: /abrir menu/i }).click();
  await expect(page.getByRole("navigation", { name: /navegaci/i })).toBeVisible();
}

test.describe("responsive mobile", () => {
  test("login mobile muestra shell sin overflow horizontal", async ({ page }) => {
    await useMobileViewport(page);
    await login(page);

    await expect(page.getByRole("button", { name: /abrir menu/i })).toBeVisible();
    await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();
    await expectNoHorizontalOverflow(page);
  });

  test("dashboard mobile no tiene overflow horizontal", async ({ page }) => {
    await useMobileViewport(page);
    await login(page);

    await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();
    await expectNoHorizontalOverflow(page);
  });

  test("hamburguesa abre, navega a alertas y cierra drawer", async ({ page }) => {
    await useMobileViewport(page);
    await login(page);

    await openMobileMenu(page);
    await page.getByRole("navigation", { name: /navegaci/i }).getByRole("button", { name: /alertas/i }).click();

    await expect(page.getByRole("heading", { name: /alertas/i })).toBeVisible();
    await expect(page.getByRole("navigation", { name: /navegaci/i })).toBeHidden();
    await expectNoHorizontalOverflow(page);
  });

  test("configuracion mobile muestra controles principales", async ({ page }) => {
    await useMobileViewport(page);
    await login(page);

    await openMobileMenu(page);
    await page.getByRole("navigation", { name: /navegaci/i }).getByRole("button", { name: /configuraci/i }).click();

    await expect(page.getByRole("heading", { level: 2, name: /configuraci/i })).toBeVisible();
    await expect(page.getByLabel(/mbito de configuraci/i)).toBeVisible();
    await expect(page.getByTestId("ph-max")).toBeVisible();
    await expect(page.getByTestId("save-settings")).toBeVisible();
    await expectNoHorizontalOverflow(page);
  });
});
