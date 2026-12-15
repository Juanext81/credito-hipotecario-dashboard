/**
 * E2E: Authentication flow
 *
 * Requirements: 1.1, 6.5
 */

import { test, expect } from "@playwright/test";

const TEST_EMAIL = process.env.TEST_EMAIL ?? "admin@test.local";
const TEST_PASSWORD = process.env.TEST_PASSWORD ?? "Admin1234!";

test.describe("Authentication", () => {
  test("login with valid credentials redirects to dashboard", async ({ page }) => {
    await page.goto("/login");
    await page.fill('[name="email"]', TEST_EMAIL);
    await page.fill('[name="password"]', TEST_PASSWORD);
    await page.click('[type="submit"]');
    await expect(page).toHaveURL("/");
    await expect(page.locator("h1")).toContainText("Dashboard");
  });

  test("login with invalid credentials shows error", async ({ page }) => {
    await page.goto("/login");
    await page.fill('[name="email"]', TEST_EMAIL);
    await page.fill('[name="password"]', "wrong-password");
    await page.click('[type="submit"]');
    await expect(page.locator('[role="alert"]')).toBeVisible();
  });

  test("sign-out clears the session", async ({ page }) => {
    await page.goto("/login");
    await page.fill('[name="email"]', TEST_EMAIL);
    await page.fill('[name="password"]', TEST_PASSWORD);
    await page.click('[type="submit"]');
    await page.click('[data-testid="sign-out"]');
    await expect(page).toHaveURL("/login");
  });
});
