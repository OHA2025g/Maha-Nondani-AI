const { expect } = require("@playwright/test");

const API = process.env.E2E_API_URL || "http://127.0.0.1:18000";

const ACCOUNTS = {
  hq: { email: "admin@maha-nondani.gov.in", password: "Admin@1221" },
  dig: { email: "dig@maha-nondani.gov.in", password: "Dig@123" },
  digNagpur: { email: "dig.nagpur@maha-nondani.gov.in", password: "Dig@123" },
  jdr: { email: "jdr@maha-nondani.gov.in", password: "Jdr@123" },
  sro: { email: "sro@maha-nondani.gov.in", password: "Sro@123" },
};

const tokenCache = {};

async function loginViaApi(page, role = "hq") {
  const creds = ACCOUNTS[role];
  if (!tokenCache[role]) {
    let res;
    for (let attempt = 0; attempt < 6; attempt++) {
      res = await page.request.post(`${API}/api/auth/login`, { data: creds });
      if (res.status() !== 429) break;
      await page.waitForTimeout(1500 * (attempt + 1));
    }
    if (!res.ok()) {
      throw new Error(`login ${role} failed: ${res.status()} ${await res.text()}`);
    }
    const data = await res.json();
    if (!data.token) {
      throw new Error(`login ${role} missing token: ${JSON.stringify(data)}`);
    }
    tokenCache[role] = data;
  }
  const data = tokenCache[role];
  const persist = async () => {
    await page.evaluate(
      ({ token, theme, role }) => {
        localStorage.setItem("mn_token", token);
        localStorage.setItem("maha-nondani-theme", theme || "light");
        if (role) localStorage.setItem("mn_perspective", role);
        localStorage.removeItem("mn_preview_division");
        localStorage.removeItem("mn_preview_district");
        localStorage.removeItem("mn_preview_office");
      },
      { token: data.token, theme: "light", role: data.user?.role },
    );
  };
  await page.goto("/login");
  await persist();
  await page.reload();
  await page.getByText("Authenticating").waitFor({ state: "hidden", timeout: 15_000 }).catch(() => {});
  if (await page.getByTestId("auth-form").isVisible().catch(() => false)) {
    await persist();
    await page.reload();
  }
  return data;
}

async function setTheme(page, theme) {
  await page.evaluate((t) => {
    localStorage.setItem("maha-nondani-theme", t);
    document.documentElement.classList.toggle("dark", t === "dark");
  }, theme);
}

async function selectFirstNamed(page, testid, prefer) {
  const select = page.getByTestId(testid);
  await expect(select).toBeVisible({ timeout: 30_000 });
  const values = await select.locator("option").evaluateAll((opts) =>
    opts.map((o) => o.value).filter(Boolean),
  );
  expect(values.length, `${testid} should have options`).toBeGreaterThan(0);
  const value = (prefer && values.includes(prefer)) ? prefer : values[0];
  await select.selectOption(value);
  return value;
}

module.exports = { API, ACCOUNTS, loginViaApi, setTheme, selectFirstNamed };
