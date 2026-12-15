/**
 * E2E: Credit Answer filtering and CSV export
 *
 * Requirements: 3.1, 3.4
 */

import { test, expect } from "@playwright/test";

test.use({ storageState: "e2e/.auth/user.json" });

test.describe("Credit Answers", () => {
  test("can filter by status", async ({ page }) => {
    await page.goto("/");
    await page.selectOption("select[id='status-filter']", "approved");
    await expect(page.locator("table tbody tr").first()).toBeVisible();
  });

  test("export button triggers file download", async ({ page }) => {
    await page.goto("/");
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.click("button:has-text('Exportar CSV')"),
    ]);
    expect(download.suggestedFilename()).toMatch(/credit_answers.*\.csv/);
  });
});
