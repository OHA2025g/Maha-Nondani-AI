const { test, expect } = require("@playwright/test");
const { API, loginViaApi, selectFirstNamed } = require("./helpers");

function codeFrom(body) {
  const detail = body && body.detail;
  if (detail && typeof detail === "object") return detail.code;
  return "";
}

test.describe("Division Command Centre", () => {
  test("DIG lands on /division, KPI → REV-06 with division, Back to division header", async ({ page }) => {
    await loginViaApi(page, "dig");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    await expect(page).toHaveURL(/\/division/, { timeout: 30_000 });
    await expect(page.getByTestId("division-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("executive-header")).toHaveCount(0);

    await page.getByTestId("kpi-revenue").click();
    await expect(page).toHaveURL(/\/metrics\/REV-06/, { timeout: 30_000 });
    expect(page.url()).toMatch(/division=Pune/);
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await expect(page.getByTestId("metric-hero")).toBeVisible({ timeout: 60_000 });

    const district = await selectFirstNamed(page, "metric-filter-district", "Pune");
    await expect(page).toHaveURL(/district=/, { timeout: 30_000 });
    expect(page.url()).toContain(district);

    await selectFirstNamed(page, "metric-filter-sro");
    await expect(page).toHaveURL(/sro=/, { timeout: 30_000 });

    await page.getByTestId("metric-filter-back").click();
    await expect(page.getByTestId("division-header")).toBeVisible({ timeout: 30_000 });
    await expect(page).toHaveURL(/\/division/);
  });

  test("HQ still uses statewide Command Centre on /", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    if (await page.getByTestId("auth-form").isVisible().catch(() => false)) {
      await loginViaApi(page, "hq");
      await page.goto("/");
    }
    await expect(page.getByTestId("executive-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("division-header")).toHaveCount(0);
    await expect(page).toHaveURL(/\/(?:\?|$)/);
  });

  test("DIG other-division drill is 403", async ({ page }) => {
    const dig = await loginViaApi(page, "dig");
    const denied = await page.request.get(`${API}/api/executive/drill/division/Nagpur`, {
      headers: { Authorization: `Bearer ${dig.token}` },
    });
    expect(denied.status()).toBe(403);
    expect(codeFrom(await denied.json())).toBe("unauthorized_scope");

    const allowed = await page.request.get(`${API}/api/executive/drill/division/Pune`, {
      headers: { Authorization: `Bearer ${dig.token}` },
    });
    expect(allowed.status()).toBe(200);
  });

  test("Nagpur DIG is 403 on Pune and 200 on Nagpur", async ({ page }) => {
    const dig = await loginViaApi(page, "digNagpur");
    const denied = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&division=Pune`, {
      headers: { Authorization: `Bearer ${dig.token}` },
    });
    expect(denied.status()).toBe(403);
    expect(codeFrom(await denied.json())).toBe("unauthorized_scope");

    const allowed = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&division=Nagpur`, {
      headers: { Authorization: `Bearer ${dig.token}` },
    });
    expect(allowed.status()).toBe(200);

    await page.goto("/");
    await expect(page.getByTestId("division-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("division-header")).toContainText("Nagpur");
  });

  test("HQ DIG perspective + X-Division Nagpur scopes metrics", async ({ page }) => {
    const hq = await loginViaApi(page, "hq");
    const headers = {
      Authorization: `Bearer ${hq.token}`,
      "X-Perspective": "DIG",
      "X-Division": "Nagpur",
    };
    const ok = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26`, { headers });
    expect(ok.status()).toBe(200);
    expect((await ok.json()).scope.division).toBe("Nagpur");
    const deny = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&division=Pune`, { headers });
    expect(deny.status()).toBe(403);
    expect(codeFrom(await deny.json())).toBe("unauthorized_scope");
  });

  test("HQ JDR/SRO perspective + X-District Nagpur scopes metrics", async ({ page }) => {
    const hq = await loginViaApi(page, "hq");
    const jdrHeaders = {
      Authorization: `Bearer ${hq.token}`,
      "X-Perspective": "JDR",
      "X-District": "Nagpur",
    };
    const jdrOk = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26`, { headers: jdrHeaders });
    expect(jdrOk.status()).toBe(200);
    expect((await jdrOk.json()).scope.district).toBe("Nagpur");
    const jdrDeny = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Pune`, { headers: jdrHeaders });
    expect(jdrDeny.status()).toBe(403);

    const sroHeaders = {
      Authorization: `Bearer ${hq.token}`,
      "X-Perspective": "SRO",
      "X-District": "Nagpur",
      "X-Office": "Nagpur SRO 1",
    };
    const sroOk = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Nagpur`, { headers: sroHeaders });
    expect(sroOk.status()).toBe(200);
    const sroDeny = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Pune`, { headers: sroHeaders });
    expect(sroDeny.status()).toBe(403);

    const jdr = await loginViaApi(page, "jdr");
    const spoof = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Nagpur`, {
      headers: { Authorization: `Bearer ${jdr.token}`, "X-District": "Nagpur" },
    });
    expect(spoof.status()).toBe(403);
    expect(codeFrom(await spoof.json())).toBe("unauthorized_scope");
  });

  test("DIG workspace D3–D6 extras and D4 PEN-01 keep catalog IDs", async ({ page }) => {
    await loginViaApi(page, "dig");
    await page.goto("/division/workspaces/3");
    await expect(page.getByTestId("div-ws-header")).toBeVisible({ timeout: 60_000 });
    await expect(page.getByTestId("div-ws-sro-table")).toBeVisible({ timeout: 30_000 });
    await page.goto("/division/workspaces/4");
    await expect(page.getByTestId("div-ws-pendency-table")).toBeVisible({ timeout: 30_000 });
    await page.getByTestId("ws-kpi-PEN-01").click();
    await expect(page).toHaveURL(/\/metrics\/PEN-01/, { timeout: 30_000 });
    expect(page.url()).toMatch(/division=Pune/);
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await page.goto("/division/workspaces/5");
    await expect(page.getByTestId("div-ws-header")).toBeVisible({ timeout: 30_000 });
    if (await page.getByText("Failed to load workspace").isVisible().catch(() => false)) {
      await page.waitForTimeout(1500);
      await page.reload();
    }
    await expect(page.getByTestId("div-ws-risk")).toBeVisible({ timeout: 30_000 });
    await page.goto("/division/workspaces/6");
    await expect(page.getByTestId("div-ws-header")).toBeVisible({ timeout: 30_000 });
    if (await page.getByText("Failed to load workspace").isVisible().catch(() => false)) {
      await page.waitForTimeout(1500);
      await page.reload();
    }
    await expect(page.getByTestId("div-ws-funnel")).toBeVisible({ timeout: 30_000 });
  });

  test("DIG district table opens District Command Centre", async ({ page }) => {
    await loginViaApi(page, "dig");
    await page.goto("/division");
    await expect(page.getByTestId("division-header")).toBeVisible({ timeout: 60_000 });
    await page.getByTestId("tab-districts").click();
    await expect(page.getByTestId("division-district-table")).toBeVisible({ timeout: 30_000 });
    await page.getByTestId("division-district-table").locator("tbody tr").first().click();
    await expect(page).toHaveURL(/\/district/, { timeout: 30_000 });
    expect(page.url()).toMatch(/district=/);
    await expect(page.getByTestId("district-header")).toBeVisible({ timeout: 60_000 });
    await page.getByTestId("cc-ladder-parent").click();
    await expect(page.getByTestId("division-header")).toBeVisible({ timeout: 30_000 });
  });
});
