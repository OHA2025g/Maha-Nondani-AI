const { test, expect } = require("@playwright/test");
const { API, loginViaApi } = require("./helpers");

function codeFrom(body) {
  const detail = body && body.detail;
  if (detail && typeof detail === "object") return detail.code;
  return "";
}

test.describe("role matrix · live JWT geo clamp", () => {
  test("HQ may open another district; DIG/JDR/SRO other-geo is 403", async ({ page }) => {
    const hq = await loginViaApi(page, "hq");
    const hqOk = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Nagpur`, {
      headers: { Authorization: `Bearer ${hq.token}` },
    });
    expect(hqOk.status()).toBe(200);

    const dig = await loginViaApi(page, "dig");
    const digHome = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26`, {
      headers: { Authorization: `Bearer ${dig.token}` },
    });
    expect(digHome.status()).toBe(200);
    const digDeny = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&division=Nagpur`, {
      headers: { Authorization: `Bearer ${dig.token}` },
    });
    expect(digDeny.status()).toBe(403);
    expect(codeFrom(await digDeny.json())).toBe("unauthorized_scope");

    for (const role of ["jdr", "sro"]) {
      const session = await loginViaApi(page, role);
      const headers = { Authorization: `Bearer ${session.token}` };
      const allowed = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Pune`, { headers });
      expect(allowed.status(), role).toBe(200);
      const denied = await page.request.get(`${API}/api/metrics/REV-06/summary?fy=2025-26&district=Nagpur`, { headers });
      expect(denied.status(), role).toBe(403);
      expect(codeFrom(await denied.json())).toBe("unauthorized_scope");
    }

    await loginViaApi(page, "jdr");
    await page.goto("/metrics/REV-06?fy=2025-26&district=Nagpur");
    await expect(page.getByTestId("metric-state-unauthorized")).toBeVisible({ timeout: 30_000 });
  });
});
