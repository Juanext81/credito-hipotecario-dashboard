/**
 * E2E: Constructora CRUD
 *
 * Requirements: 2.1
 */

import { test, expect } from "@playwright/test";

test.use({ storageState: "e2e/.auth/admin.json" });

test.describe("Constructora CRUD", () => {
  test("lists constructoras", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("h2:has-text('Constructoras')")).toBeVisible();
    await expect(page.locator("table tbody tr").first()).toBeVisible();
  });

  test("admin can deactivate a constructora", async ({ page }) => {
    await page.goto("/");
    const deactivateBtn = page.locator("button:has-text('Desactivar')").first();
    await deactivateBtn.click();
    await expect(page.locator("text=Inactivo").first()).toBeVisible();
  });
});
