/**
 * E2E: AI analysis request
 *
 * Requirements: 4.1
 */

import { test, expect } from "@playwright/test";

test.use({ storageState: "e2e/.auth/admin.json" });

test.describe("AI Analysis", () => {
  test("submits a natural-language query and receives a response", async ({ page }) => {
    await page.goto("/");
    const input = page.locator("input[placeholder*='lenguaje natural']");
    await input.fill("¿Cuáles son las constructoras con mayor tasa de aprobación?");
    await page.click("button:has-text('Consultar')");
    // Wait up to 60s for a result to appear.
    await expect(page.locator(".bg-gray-50.text-gray-700").first()).toBeVisible({
      timeout: 60_000,
    });
  });
});
