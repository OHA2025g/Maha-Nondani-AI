const { test, expect } = require("@playwright/test");
const { loginViaApi } = require("./helpers");

const PII = /\b(Asha|Ravi|Anil Deshmukh)\b/i;

async function assertMaskedCharts(page, role) {
  await loginViaApi(page, role);
  await page.goto("/fraud");
  await expect(page.getByTestId("fraud-header")).toBeVisible({ timeout: 30_000 });
  await page.getByTestId("fraud-tabs").getByText("Top Networks").click();
  const summary = page.getByTestId("networks-risk-summary");
  await expect(summary).toBeVisible();
  await expect(summary).not.toHaveText(PII);

  const firstRow = page.getByTestId("networks-table").locator("tbody tr").first();
  if (await firstRow.count()) {
    await firstRow.click();
    await expect(page.getByTestId("network-graph")).toBeVisible({ timeout: 20_000 });
    const graph = page.getByTestId("network-graph-viz-body");
    await expect(graph).toBeVisible();
    await expect(graph).not.toHaveText(PII);
    const nodes = page.locator('[data-testid^="network-graph-viz-node-"]');
    const count = await nodes.count();
    let sawMaskedParty = false;
    for (let i = 0; i < count; i++) {
      await nodes.nth(i).click();
      const lab = page.getByTestId("network-node-label");
      if (!(await lab.isVisible())) continue;
      const typ = await page.locator('[data-testid="network-node-label"] + div').innerText();
      if (/party/i.test(typ)) {
        await expect(lab).toHaveText(/masked/i);
        sawMaskedParty = true;
        break;
      }
    }
    expect(sawMaskedParty || count === 0).toBeTruthy();
    await expect(page.getByTestId("network-legend")).toBeVisible();
  }
}

test.describe("role matrix · DIG / SRO masking in charts", () => {
  test("DIG masked labels stay masked in tooltips and legends", async ({ page }) => {
    await assertMaskedCharts(page, "dig");
  });

  test("SRO masked labels stay masked in tooltips and legends", async ({ page }) => {
    await assertMaskedCharts(page, "sro");
  });
});
