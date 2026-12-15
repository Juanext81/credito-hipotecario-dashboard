/**
 * E2E: Session idle timeout
 *
 * Requirements: 6.5
 */

import { test, expect } from "@playwright/test";

test.use({ storageState: "e2e/.auth/user.json" });

test("idle session is terminated after simulated inactivity", async ({ page }) => {
  await page.goto("/");

  // Override the timeout to 1 s for the test.
  await page.evaluate(() => {
    // Monkey-patch the idle timeout for testing purposes.
    (window as any).__IDLE_TIMEOUT_MS = 1000;
  });

  // Wait 2 seconds without any activity.
  await page.waitForTimeout(2000);

  // The user should be redirected to /login after sign-out.
  await expect(page).toHaveURL("/login", { timeout: 5000 });
});
