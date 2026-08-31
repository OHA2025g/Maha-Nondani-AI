const { test, expect } = require("@playwright/test");
const { loginViaApi } = require("./helpers");

test.describe("citizen journey path smoke", () => {
  test("HQ: command centre → registry → KPI drill → digital experience → back", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/citizen");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});

    await expect(page.getByTestId("citizen-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("cz-completion")).toBeVisible();
    await expect(page.getByTestId("cz-friction")).toBeVisible();

    await page.getByTestId("cj-registry-link").click();
    await expect(page).toHaveURL(/\/citizen-journey\/registry/, { timeout: 30_000 });
    await expect(page.getByTestId("cj-registry-page")).toBeVisible();
    await expect(page.getByTestId("cj-registry-table")).toBeVisible({ timeout: 30_000 });

    const firstKpi = page.getByTestId("cj-registry-table").locator("tbody tr").first().locator("a").first();
    await expect(firstKpi).toBeVisible();
    await firstKpi.click();
    await expect(page).toHaveURL(/\/citizen-journey\/kpi\/CJ-KPI-/, { timeout: 30_000 });
    await expect(page.getByTestId("cj-kpi-detail")).toBeVisible();
    await expect(page.getByTestId("cj-hero-value")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("cj-metric-filters")).toBeVisible();

    await page.getByTestId("cj-kpi-back").click();
    await expect(page.getByTestId("cj-registry-page")).toBeVisible({ timeout: 30_000 });

    await page.goto("/citizen");
    await page.getByTestId("cj-nav-M4").click();
    await expect(page).toHaveURL(/\/citizen-journey\/digital/, { timeout: 30_000 });
    await expect(page.getByTestId("cj-experience-digital")).toBeVisible({ timeout: 60_000 });
  });

  test("HQ: friction heatmap tab and district view switcher", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/citizen");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("citizen-header")).toBeVisible({ timeout: 60_000 });

    await page.getByTestId("citizen-tabs").getByRole("button", { name: "Friction Heatmap" }).click();
    await expect(page.getByTestId("friction-heatmap")).toBeVisible();
    await page.getByTestId("friction-view-district").click();
    await expect(page.getByTestId("friction-heatmap-grid")).toBeVisible({ timeout: 30_000 });
  });

  test("HQ: module M4 link from registry grid", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/citizen-journey/registry");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("cj-module-link-M4")).toBeVisible({ timeout: 60_000 });
    await page.getByTestId("cj-module-link-M4").click();
    await expect(page).toHaveURL(/\/citizen-journey\/(digital|module\/M4)/, { timeout: 30_000 });
  });
});
