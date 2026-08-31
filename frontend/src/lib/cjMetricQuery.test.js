import { cjKpiPath, formatCjValue, readCjSearch } from "./cjMetricQuery";
import { cjModulePath, cjModuleHref, shouldRedirectModuleRoute, cjModuleUsesDashboard } from "./cjModuleQuery";
import { cjStagePath, stageSlug } from "./cjStageQuery";

describe("cjMetricQuery", () => {
  it("builds drill path", () => {
    expect(cjKpiPath("CJ-KPI-002")).toBe("/citizen-journey/kpi/CJ-KPI-002");
  });

  it("reads URL search params", () => {
    const p = new URLSearchParams("fy=2025-26&district=Pune&journeyStage=Payment");
    const scope = readCjSearch(p);
    expect(scope.fy).toBe("2025-26");
    expect(scope.extras.district).toBe("Pune");
    expect(scope.extras.journeyStage).toBe("Payment");
  });

  it("formats values by unit", () => {
    expect(formatCjValue(49.0, "%")).toBe("49.0%");
    expect(formatCjValue(100000, "count")).toMatch(/000/);
    expect(formatCjValue(null, "%")).toBe("—");
  });
});

describe("cjModuleQuery", () => {
  it("builds module path", () => {
    expect(cjModulePath("M1")).toBe("/citizen-journey/module/M1");
    expect(cjModulePath("M14")).toBe("/citizen-journey/module/M14");
  });

  it("maps primary visual routes", () => {
    expect(cjModuleHref("M1")).toBe("/citizen");
    expect(cjModuleHref("M4")).toBe("/citizen-journey/digital");
    expect(cjModuleHref("M2")).toBe("/citizen-journey/module/M2");
  });

  it("redirects sparse module dashboards to experience/command routes", () => {
    expect(cjModuleUsesDashboard("M2")).toBe(true);
    expect(cjModuleUsesDashboard("M3")).toBe(true);
    expect(shouldRedirectModuleRoute("M1")).toBe(true);
    expect(shouldRedirectModuleRoute("M4")).toBe(true);
    expect(shouldRedirectModuleRoute("M2")).toBe(false);
  });
});

describe("cjStageQuery", () => {
  it("builds stage drill path", () => {
    expect(stageSlug("Payment")).toBe("payment");
    expect(cjStagePath("Application / Forms")).toBe("/citizen-journey/stage/application-forms");
  });
});
