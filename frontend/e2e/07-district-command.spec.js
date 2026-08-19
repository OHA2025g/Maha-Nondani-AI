const { test, expect } = require("@playwright/test");
const { API, loginViaApi, selectFirstNamed } = require("./helpers");

function codeFrom(body) {
  const detail = body && body.detail;
  if (detail && typeof detail === "object") return detail.code;
  return "";
}

test.describe("District Command Centre", () => {
  test("JDR lands on /district, KPI → REV-06 with district, Back to district header", async ({ page }) => {
    await loginViaApi(page, "jdr");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page).toHaveURL(/\/district/, { timeout: 30_000 });
    await expect(page.getByTestId("district-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("executive-header")).toHaveCount(0);

    await page.getByTestId("kpi-revenue").click();
    await expect(page).toHaveURL(/\/metrics\/REV-06/, { timeout: 30_000 });
    expect(page.url()).toMatch(/district=Pune/);
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await expect(page.getByTestId("metric-hero")).toBeVisible({ timeout: 60_000 });

    await selectFirstNamed(page, "metric-filter-sro");
    await expect(page).toHaveURL(/sro=/, { timeout: 30_000 });

    await page.getByTestId("metric-filter-back").click();
    await expect(page.getByTestId("district-header")).toBeVisible({ timeout: 30_000 });
    await expect(page).toHaveURL(/\/district/);
  });

  test("HQ still uses statewide Command Centre on /", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("executive-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("district-header")).toHaveCount(0);
    await expect(page).toHaveURL(/\/(?:\?|$)/);
  });

  test("JDR other-district drill is 403", async ({ page }) => {
    const jdr = await loginViaApi(page, "jdr");
    const headers = { Authorization: `Bearer ${jdr.token}` };
    let denied;
    for (let attempt = 0; attempt < 6; attempt++) {
      denied = await page.request.get(`${API}/api/executive/drill/district/Nagpur`, { headers });
      if (denied.status() !== 429) break;
      await page.waitForTimeout(1500 * (attempt + 1));
    }
    expect(denied.status()).toBe(403);
    expect(codeFrom(await denied.json())).toBe("unauthorized_scope");

    let allowed;
    for (let attempt = 0; attempt < 6; attempt++) {
      allowed = await page.request.get(`${API}/api/executive/drill/district/Pune`, { headers });
      if (allowed.status() !== 429) break;
      await page.waitForTimeout(1500 * (attempt + 1));
    }
    expect(allowed.status()).toBe(200);
  });

  test("JDR workspaces D3–D6 extras and D4 PEN-01 keep catalog IDs", async ({ page }) => {
    await loginViaApi(page, "jdr");
    await page.goto("/district/workspaces/3");
    await expect(page.getByTestId("dist-ws-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("dist-ws-sro-table")).toBeVisible({ timeout: 30_000 });
    await page.goto("/district/workspaces/4");
    await expect(page.getByTestId("dist-ws-pendency")).toBeVisible({ timeout: 30_000 });
    await page.getByTestId("ws-kpi-PEN-01").click();
    await expect(page).toHaveURL(/\/metrics\/PEN-01/, { timeout: 30_000 });
    expect(page.url()).toMatch(/district=Pune/);
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await page.goto("/district/workspaces/5");
    await expect(page.getByTestId("dist-ws-header")).toBeVisible({ timeout: 30_000 });
    if (await page.getByText("Failed to load workspace").isVisible().catch(() => false)) {
      await page.waitForTimeout(1500);
      await page.reload();
    }
    await expect(page.getByTestId("dist-ws-risk")).toBeVisible({ timeout: 30_000 });
    await page.goto("/district/workspaces/6");
    await expect(page.getByTestId("dist-ws-header")).toBeVisible({ timeout: 30_000 });
    if (await page.getByText("Failed to load workspace").isVisible().catch(() => false)) {
      await page.waitForTimeout(1500);
      await page.reload();
    }
    await expect(page.getByTestId("dist-ws-funnel")).toBeVisible({ timeout: 30_000 });
  });

  test("JDR SRO table opens SRO Command Centre", async ({ page }) => {
    await loginViaApi(page, "jdr");
    await page.goto("/district");
    await expect(page.getByTestId("district-header")).toBeVisible({ timeout: 60_000 });
    await page.getByTestId("tab-sros").click();
    await expect(page.getByTestId("district-sro-table")).toBeVisible({ timeout: 30_000 });
    await page.getByTestId("district-sro-table").locator("tbody tr").first().click();
    await expect(page).toHaveURL(/\/sro/, { timeout: 30_000 });
    expect(page.url()).toMatch(/office=/);
    await expect(page.getByTestId("sro-header")).toBeVisible({ timeout: 60_000 });
    await page.getByTestId("cc-ladder-parent").click();
    await expect(page.getByTestId("district-header")).toBeVisible({ timeout: 30_000 });
  });
});
