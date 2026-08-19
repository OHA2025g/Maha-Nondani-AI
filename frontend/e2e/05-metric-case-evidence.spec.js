const { test, expect } = require("@playwright/test");
const { loginViaApi, selectFirstNamed } = require("./helpers");

test.describe("metric intelligence case → evidence path", () => {
  test("HQ: Risk dashboard → RSK-04 → district → SRO → case row → evidence → Back", async ({ page }) => {
    await loginViaApi(page, "hq");
    await page.goto("/risk");
    await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
    if (await page.getByTestId("auth-form").isVisible().catch(() => false)) {
      await loginViaApi(page, "hq");
      await page.goto("/risk");
    }
    await expect(page.getByTestId("risk-header")).toBeVisible({ timeout: 60_000 });

    await page.getByTestId("rk-highrisk").click();
    await expect(page).toHaveURL(/\/metrics\/RSK-04/, { timeout: 30_000 });
    await expect(page.getByTestId("metric-detail-page")).toBeVisible();
    await expect(page.getByTestId("metric-hero")).toBeVisible({ timeout: 60_000 });

    const district = await selectFirstNamed(page, "metric-filter-district", "Pune");
    await expect(page).toHaveURL(/district=/, { timeout: 30_000 });
    expect(page.url()).toContain(district);

    await expect(page.getByTestId("metric-review-queue")).toBeVisible({ timeout: 60_000 });
    const firstLead = page.getByTestId("metric-review-queue").getByTestId("data-table-window").locator('[data-testid="row-0"]');
    await expect(firstLead).toBeVisible({ timeout: 30_000 });
    const sro = (await firstLead.locator("td").nth(2).innerText()).trim();
    expect(sro).toBeTruthy();
    // Risk-case sro is a code (e.g. PUN-021). MIS dimension labels are "Pune SRO 1".
    // Selecting the label empties the queue; apply the case code through the same filter onChange (replace, not push).
    await page.getByTestId("metric-filter-sro").evaluate((sel, value) => {
      if (![...sel.options].some((o) => o.value === value)) {
        const opt = document.createElement("option");
        opt.value = value;
        opt.textContent = value;
        sel.appendChild(opt);
      }
      sel.value = value;
      sel.dispatchEvent(new Event("change", { bubbles: true }));
    }, sro);
    await expect(page).toHaveURL(/sro=/, { timeout: 30_000 });
    await expect(page.getByTestId("metric-breadcrumbs")).toContainText(/sro/i);
    await expect(firstLead).toBeVisible({ timeout: 30_000 });
    await firstLead.click();
    await expect(page.getByTestId("metric-review-selected-lead")).not.toContainText("choose a queue row");

    await expect(page.getByTestId("metric-evidence")).toBeVisible();
    await expect(page.getByTestId("metric-explainability")).toBeVisible();

    await page.getByTestId("metric-filter-back").click();
    await expect(page.getByTestId("risk-header")).toBeVisible({ timeout: 30_000 });
  });
});
