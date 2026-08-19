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
    await expect(page.getByTestId("metric-breadcrumbs")).toContainText(/sro/i);

    await page.getByTestId("metric-filter-back").click();
    await expect(page.getByTestId("executive-header")).toBeVisible({ timeout: 30_000 });
    await expect(page).toHaveURL(/\/(?:\?|$)/);
  });
});
