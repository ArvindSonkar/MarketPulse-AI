import { expect, test } from "@playwright/test";

test.beforeEach(async ({ request, page }) => {
  await request.post("http://127.0.0.1:18100/test-control?mode=ready");
  // The browser must never request providers or a cross-origin backend.
  await page.route("**/*", route => new URL(route.request().url()).origin === "http://127.0.0.1:3100" ? route.continue() : route.abort());
});

test("desktop shell shows honest placeholders, connectivity and keyboard navigation", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Backend connected", exact: true })).toBeVisible();
  await expect(page.getByText("Service-only readiness.", { exact: false })).toBeVisible();
  await expect(page.getByText("No data available", { exact: true })).toHaveCount(4);
  await expect(page.getByText("Planned · unavailable", { exact: true })).toHaveCount(4);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/#main$/);
  await page.getByRole("link", { name: "Research outlook", exact: true }).click();
  await expect(page).toHaveURL(/#research$/);
  expect(await page.locator("body").innerText()).not.toContain("SYNTHETIC_BROWSER_LEAK_SENTINEL");
  expect(errors).toEqual([]);
  await page.evaluate(() => { (document.activeElement as HTMLElement)?.blur(); window.scrollTo({ top: 0, behavior: "instant" }); });
  await page.screenshot({ path: "test-results/dashboard-desktop.png", fullPage: true });
});

test("mobile layout fits the viewport and navigation remains usable", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Backend connected", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole("link", { name: "Workspace status", exact: true }).click();
  await expect(page.getByRole("heading", { name: "A foundation for evidence." })).toBeInViewport();
  await page.evaluate(() => { (document.activeElement as HTMLElement)?.blur(); window.scrollTo({ top: 0, behavior: "instant" }); });
  await page.screenshot({ path: "test-results/dashboard-mobile.png", fullPage: true });
});

test("loading, degraded readiness and manual recovery", async ({ page, request }) => {
  await page.route("**/api/backend-status", async route => {
    await new Promise(resolve => setTimeout(resolve, 600));
    await route.continue();
  });
  await request.post("http://127.0.0.1:18100/test-control?mode=degraded");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Checking backend" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Checking…" })).toBeDisabled();
  await expect(page.getByRole("heading", { name: "Backend not ready" })).toBeVisible();
  await request.post("http://127.0.0.1:18100/test-control?mode=ready");
  await page.getByRole("button", { name: "Check connection" }).click();
  await expect(page.getByRole("heading", { name: "Backend connected", exact: true })).toBeVisible();
});

for (const mode of ["offline", "invalid", "timeout"]) {
  test(`safe unavailable state for ${mode} backend`, async ({ page, request }) => {
    await request.post(`http://127.0.0.1:18100/test-control?mode=${mode}`);
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Backend unavailable" })).toBeVisible({ timeout: 8000 });
    await expect(page.getByRole("button", { name: "Check connection" })).toBeEnabled();
    const response = await request.get("/api/backend-status?url=https://example.test");
    expect(response.status()).toBe(503);
    expect(response.headers()["cache-control"]).toBe("no-store");
    expect(await response.text()).not.toContain("SYNTHETIC_");
    await expect(page.getByText("No data available", { exact: true })).toHaveCount(4);
  });
}

test("client request failure and timeout preserve the shell and allow retry", async ({ page }) => {
  await page.route("**/api/backend-status", route => route.abort());
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Backend unavailable" })).toBeVisible();
  await page.unroute("**/api/backend-status");
  await page.route("**/api/backend-status", async route => {
    await new Promise(resolve => setTimeout(resolve, 6000));
    await route.fulfill({ json: { status: "connected", scope: "service_only" } }).catch(() => {});
  });
  await page.getByRole("button", { name: "Check connection" }).click();
  await expect(page.getByRole("heading", { name: "Backend unavailable" })).toBeVisible({ timeout: 8000 });
  await page.unroute("**/api/backend-status");
  await page.getByRole("button", { name: "Check connection" }).click();
  await expect(page.getByRole("heading", { name: "Backend connected", exact: true })).toBeVisible();
});
