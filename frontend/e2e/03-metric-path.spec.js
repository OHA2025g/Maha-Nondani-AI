const { test, expect } = require("@playwright/test");
const { loginViaApi, selectFirstNamed } = require("./helpers");

test.describe("metric intelligence path smoke", () => {
  test("HQ: Command Centre card → REV-06 → district → SRO → Back", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    if (await page.getByTestId("auth-form").isVisible().catch(() => false)) {
      await loginViaApi(page, "hq");
      await page.goto("/");
    }
    await expect(page.getByTestId("executive-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("insight-pack")).toBeVisible();
    await expect(page.getByTestId("insight-pack-insights")).toBeVisible();
    const tabOverflow = await page.getByTestId("executive-tabs").evaluate((el) => ({
      scrollHeight: el.scrollHeight,
      clientHeight: el.clientHeight,
    }));
    expect(tabOverflow.scrollHeight).toBeLessThanOrEqual(tabOverflow.clientHeight + 1);

    await page.getByTestId("kpi-revenue").click();
    await expect(page).toHaveURL(/\/metrics\/REV-06/, { timeout: 30_000 });
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await expect(page.getByTestId("metric-hero")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("metric-filters")).toBeVisible();

    const district = await selectFirstNamed(page, "metric-filter-district", "Pune");
    await expect(page).toHaveURL(/district=/, { timeout: 30_000 });
    expect(page.url()).toContain(district);

    await selectFirstNamed(page, "metric-filter-sro");
    await expect(page).toHaveURL(/sro=/, { timeout: 30_000 });
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await expect(page.getByTestId("metric-crumb-sro")).toBeVisible();

    await page.getByTestId("metric-filter-back").click();
    await expect(page.getByTestId("executive-header")).toBeVisible({ timeout: 30_000 });
    await expect(page).toHaveURL(/\/(?:\?|$)/);
  });

  test("HQ: Forecasting page shows insight pack", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/forecast");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("forecast-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("insight-pack")).toBeVisible();
    await expect(page.getByTestId("insight-pack-recs")).toBeVisible();
  });

  test("HQ: REV-06 map click writes district to URL", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/metrics/REV-06?fy=2025-26");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("metric-detail-page")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("metric-geography")).toBeVisible({ timeout: 60_000 });
    const mapDistrict = page.getByTestId("map-district-Pune");
    await expect(mapDistrict).toBeVisible({ timeout: 30_000 });
    await mapDistrict.click();
    await expect(page).toHaveURL(/district=Pune/, { timeout: 30_000 });
  });

  test("HQ: REV-06 heatmap cell updates URL district or article", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/metrics/REV-06?fy=2025-26");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("metric-detail-page")).toBeVisible({ timeout: 60_000 });
    const heat = page.getByTestId("metric-heatmap-grid");
    await expect(heat).toBeVisible({ timeout: 60_000 });
    const cell = heat.locator("tbody button").first();
    await expect(cell).toBeVisible();
    await cell.click();
    await expect(page).toHaveURL(/district=|article=/, { timeout: 30_000 });
  });
});
