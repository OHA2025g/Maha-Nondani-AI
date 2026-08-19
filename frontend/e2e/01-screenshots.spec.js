const { test, expect } = require("@playwright/test");
const { loginViaApi, setTheme } = require("./helpers");

const PAGES = [
  { path: "/", ready: "executive-header" },
  { path: "/citizen", ready: "citizen-header" },
  { path: "/office", ready: "office-header" },
  { path: "/forecast", ready: "forecast-header" },
  { path: "/fraud", ready: "fraud-header" },
  { path: "/risk", ready: "risk-header" },
  { path: "/work", ready: "work-header" },
  { path: "/admin", ready: "admin-header" },
  { path: "/admin/data", ready: "admin-data-header" },
  { path: "/refund", ready: "refund-header" },
  { path: "/asr", ready: "asr-header" },
  { path: "/labs", ready: "labs-header" },
  { path: "/metrics/REV-06", ready: "metric-detail-page" },
  { path: "/executive/workspaces/1", ready: "exec-ws-header" },
  { path: "/division", ready: "division-header" },
  { path: "/division/workspaces/1", ready: "div-ws-header" },
  { path: "/district", ready: "district-header" },
  { path: "/district/workspaces/1", ready: "dist-ws-header" },
  { path: "/sro", ready: "sro-header" },
  { path: "/sro/workspaces/1", ready: "sro-ws-header" },
  { path: "/public", ready: "public-csat", public: true },
];

test.describe("converted pages · both themes", () => {
  for (const pageSpec of PAGES) {
    for (const theme of ["light", "dark"]) {
      test(`${pageSpec.path} ${theme}`, async ({ page }) => {
        if (!pageSpec.public) {
          await loginViaApi(page, "hq");
        }
        await page.goto(pageSpec.path);
        await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
        if (await page.getByTestId("auth-form").isVisible().catch(() => false)) {
          await loginViaApi(page, "hq");
          await page.goto(pageSpec.path);
        }
        await expect(page.getByTestId(pageSpec.ready)).toBeVisible({ timeout: 60_000 });
        if (!pageSpec.public) {
          await setTheme(page, theme);
        } else if (theme === "dark") {
          await page.evaluate(() => {
            localStorage.setItem("maha-nondani-theme", "dark");
            document.documentElement.classList.add("dark");
          });
        }
        await expect(page).toHaveScreenshot(`${pageSpec.path.replace(/\W+/g, "_") || "home"}-${theme}.png`, {
          fullPage: true,
        });
      });
    }
  }
});
