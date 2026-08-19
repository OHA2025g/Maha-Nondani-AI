const { test, expect } = require("@playwright/test");
const { API, loginViaApi, selectFirstNamed } = require("./helpers");

function codeFrom(body) {
  const detail = body && body.detail;
  if (detail && typeof detail === "object") return detail.code;
  return "";
}

test.describe("SRO Command Centre", () => {
  test("SRO lands on /sro, KPI → REV-06 with sro, Back to sro header", async ({ page }) => {
    await loginViaApi(page, "sro");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page).toHaveURL(/\/sro/, { timeout: 30_000 });
    await expect(page.getByTestId("sro-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("executive-header")).toHaveCount(0);

    await page.getByTestId("kpi-revenue").click();
    await expect(page).toHaveURL(/\/metrics\/REV-06/, { timeout: 30_000 });
    expect(page.url()).toMatch(/sro=/);
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await expect(page.getByTestId("metric-hero")).toBeVisible({ timeout: 60_000 });

    await selectFirstNamed(page, "metric-filter-sro");
    await expect(page).toHaveURL(/sro=/, { timeout: 30_000 });

    await page.getByTestId("metric-filter-back").click();
    await expect(page.getByTestId("sro-header")).toBeVisible({ timeout: 30_000 });
    await expect(page).toHaveURL(/\/sro/);
  });

  test("HQ still uses statewide Command Centre on /", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page.getByTestId("executive-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("sro-header")).toHaveCount(0);
    await expect(page).toHaveURL(/\/(?:\?|$)/);
  });

  test("SRO other-office drill is 403", async ({ page }) => {
    const sro = await loginViaApi(page, "sro");
    const headers = { Authorization: `Bearer ${sro.token}` };
    let denied;
    for (let attempt = 0; attempt < 6; attempt++) {
      denied = await page.request.get(`${API}/api/executive/drill/sro/NAG-001`, { headers });
      if (denied.status() !== 429) break;
      await page.waitForTimeout(1500 * (attempt + 1));
    }
    expect(denied.status()).toBe(403);
    expect(codeFrom(await denied.json())).toBe("unauthorized_scope");
  });

  test("SRO workspaces D3–D6 extras and D4 PEN-01 keep catalog IDs", async ({ page }) => {
    await loginViaApi(page, "sro");
    await page.goto("/sro/workspaces/3");
    await expect(page.getByTestId("sro-ws-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("sro-ws-sro-table")).toBeVisible({ timeout: 30_000 });
    await page.goto("/sro/workspaces/4");
    await expect(page.getByTestId("sro-ws-pendency")).toBeVisible({ timeout: 30_000 });
    await page.getByTestId("ws-kpi-PEN-01").click();
    await expect(page).toHaveURL(/\/metrics\/PEN-01/, { timeout: 30_000 });
    expect(page.url()).toMatch(/sro=/);
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await page.goto("/sro/workspaces/5");
    await expect(page.getByTestId("sro-ws-header")).toBeVisible({ timeout: 30_000 });
    if (await page.getByText("Failed to load workspace").isVisible().catch(() => false)) {
      await page.waitForTimeout(1500);
      await page.reload();
    }
    await expect(page.getByTestId("sro-ws-risk")).toBeVisible({ timeout: 30_000 });
    await page.goto("/sro/workspaces/6");
    await expect(page.getByTestId("sro-ws-header")).toBeVisible({ timeout: 30_000 });
    if (await page.getByText("Failed to load workspace").isVisible().catch(() => false)) {
      await page.waitForTimeout(1500);
      await page.reload();
    }
    await expect(page.getByTestId("sro-ws-funnel")).toBeVisible({ timeout: 30_000 });
  });
});
