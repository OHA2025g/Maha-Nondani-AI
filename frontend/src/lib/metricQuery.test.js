import fs from "fs";
import path from "path";
import {
  PILOT_METRICS,
  applyFilterPatch,
  applicableHeroFields,
  errorKind,
  exceptionsPageState,
  filterOptions,
  formatApiError,
  metricIdFromHref,
  metricQueryString,
  panelEnabled,
  panelViewState,
  parseExceptionsOffset,
  readMetricSearch,
  resolveMetricRoute,
  visibleFilterKeys,
  withDefaultFy,
} from "./metricQuery";
import { metricHref, relatedMetricHref } from "./metricLinks";
import { isDrillPath, isExecutivePath } from "./modules";
import { homePathForRole } from "./homePath";

const src = (...bits) => fs.readFileSync(path.join(__dirname, "..", ...bits), "utf8");

test("route /metrics/:metricId exists", () => {
  expect(src("App.js")).toContain("/metrics/:metricId");
  expect(src("App.js")).toContain('path="/division"');
  expect(src("App.js")).toContain("/division/workspaces/:workspaceId");
  expect(src("App.js")).toContain('path="/district"');
  expect(src("App.js")).toContain("/district/workspaces/:workspaceId");
  expect(src("App.js")).toContain('path="/sro"');
  expect(src("App.js")).toContain("/sro/workspaces/:workspaceId");
  expect(src("pages", "MetricDetail.js")).toContain("metric-detail-page");
  expect(src("pages", "MetricDetail.js")).toContain("metric-filters");
  expect(src("pages", "MetricDetail.js")).toContain("MetricHero");
});

test("canonical metric href is the generic page", () => {
  expect(metricHref("REV-06")).toBe("/metrics/REV-06");
  expect(metricHref("PEN-01")).toBe("/metrics/PEN-01");
  expect(metricHref("RSK-01")).toBe("/metrics/RSK-01");
  expect(metricIdFromHref("/metrics/REV-06?fy=2025-26")).toBe("REV-06");
});

test("legacy alias stays on the same route", () => {
  expect(metricHref("net_revenue_cr")).toBe("/metrics/net_revenue_cr");
  expect(resolveMetricRoute({
    metric: { id: "REV-06", alias_of: "REV-06", deprecated_alias: true },
  })).toBe("alias");
});

test("unknown and unauthorized metric resolution", () => {
  expect(resolveMetricRoute({ errorMeta: { status: 404, code: "unknown_metric" } })).toBe("unknown");
  expect(resolveMetricRoute({ errorMeta: { status: 403, code: "unauthorized" } })).toBe("unauthorized");
  expect(resolveMetricRoute({ errorMeta: { code: "unauthorized_scope" } })).toBe("unauthorized");
  expect(resolveMetricRoute({ metric: { id: "REV-06" } })).toBe("canonical");
});

test("API error objects flatten to a string", () => {
  expect(formatApiError({ message: "Unknown metric: ZZ-00" })).toBe("Unknown metric: ZZ-00");
  expect(formatApiError({ detail: { message: "Permission denied" } })).toBe("Permission denied");
  expect(errorKind({ status: 400, code: "invalid_filter" })).toBe("invalid_filter");
  expect(errorKind({ status: 500 }, "boom")).toBe("error");
});

test("URL filter synchronization", () => {
  const district = applyFilterPatch("fy=2025-26", "district", "Pune", ["fy", "district", "sro"]);
  expect(district.get("fy")).toBe("2025-26");
  expect(district.get("district")).toBe("Pune");
  expect(district.get("geoLevel")).toBe("district");
  expect(district.get("geoKey")).toBe("Pune");

  const sro = applyFilterPatch(district, "sro", "Haveli-1", ["fy", "district", "sro"]);
  expect(sro.toString()).toContain("sro=Haveli-1");
  expect(sro.get("geoLevel")).toBe("sro");

  const parsed = readMetricSearch(new URLSearchParams("fy=2025-26&district=Pune&sro=Haveli-1"));
  expect(parsed.fy).toBe("2025-26");
  expect(parsed.district).toBe("Pune");
  expect(parsed.sro).toBe("Haveli-1");

  const qs = metricQueryString(
    { fy: "2025-26", geoLevel: "district", geoKey: "Pune", district: "Pune" },
    { article: "Sale" },
  );
  expect(qs).toContain("fy=2025-26");
  expect(qs).toContain("district=Pune");
  expect(qs).toContain("article=Sale");

  expect(withDefaultFy("").get("fy")).toBe("2025-26");
});

test("pilot metrics expose the governed filter packs", () => {
  const packs = {
    "REV-06": ["fy", "month", "division", "district", "sro", "article", "landType", "channel"],
    "PEN-01": ["fy", "division", "district", "sro", "ageBucket", "officer"],
    "RSK-01": ["fy", "division", "district", "sro", "riskBand", "riskReason", "article", "propertyType"],
  };
  Object.entries(packs).forEach(([id, supported]) => {
    const keys = visibleFilterKeys({ filters: { supported, hidden: ["geoLevel", "geoKey"] } });
    PILOT_METRICS[id].mustFilters.forEach((k) => expect(keys).toContain(k));
    expect(keys).not.toContain("geoLevel");
  });
  expect(PILOT_METRICS["REV-06"].kind).toBe("financial");
  expect(PILOT_METRICS["PEN-01"].kind).toBe("operational");
  expect(PILOT_METRICS["RSK-01"].kind).toBe("risk");
});

test("related metrics preserve analytical filters", () => {
  const href = relatedMetricHref("REV-05", {
    fy: "2025-26",
    geoLevel: "district",
    geoKey: "Pune",
    district: "Pune",
    extras: { channel: "Online" },
  });
  expect(href.startsWith("/metrics/REV-05?")).toBe(true);
  expect(href).toContain("fy=2025-26");
  expect(href).toContain("district=Pune");
  expect(href).not.toContain("channel=Online");
});

test("dashboard card primary click is the metric page", () => {
  const href = metricHref("REV-06", { fy: "2025-26", district: "Pune", geoLevel: "district", geoKey: "Pune" });
  expect(href.startsWith("/metrics/REV-06?")).toBe(true);
  expect(src("components", "kit.js")).toContain("if (href) openPage()");
  expect(src("pages", "Executive.js")).toContain("onExplain");
});

test("loading empty error unauthorized never collapse to blank", () => {
  expect(panelViewState({ loading: true })).toBe("loading");
  expect(panelViewState({ error: "fail" })).toBe("error");
  expect(panelViewState({ empty: true })).toBe("empty");
  expect(panelViewState({ unauthorized: true })).toBe("unauthorized");
  expect(src("components", "metric", "MetricStates.js")).toContain("metric-state-stale");
  expect(src("components", "metric", "MetricStates.js")).toContain("insufficient");
});

test("hero shows only applicable fields", () => {
  const pen = applicableHeroFields({ formatted: "19,425", value: 19425 }, "count");
  expect(pen.map((f) => f.key)).toEqual(["current"]);
  const rev = applicableHeroFields({
    formatted: "₹1 Cr", value: 1, target: 2, variance: -1, achievement: 50, prior_period: 0.8, yoy: 4, forecast: 1.1,
  }, "₹ Cr");
  expect(rev.map((f) => f.key)).toEqual(["current", "target", "variance", "achievement", "prior", "yoy", "forecast"]);
});

test("page modules drive panel enablement", () => {
  expect(panelEnabled({ page_modules: ["trend", "geography"] }, "trend")).toBe(true);
  expect(panelEnabled({ page_modules: ["trend"] }, "exceptions")).toBe(false);
  expect(panelEnabled({ visuals: [{ visual_type: "choropleth" }] }, "geography")).toBe(true);
  expect(panelEnabled({ visuals: [{ visual_type: "waterfall" }] }, "waterfall")).toBe(true);
  expect(panelEnabled({ page_modules: ["mix", "heatmap", "funnel"] }, "mix")).toBe(true);
  expect(panelEnabled({ visuals: [{ visual_type: "sankey" }] }, "funnel")).toBe(true);
  expect(src("components", "metric", "MetricExperience.js")).toContain("metric-journey-sankey");
});

test("REV and REG filter packs keep geo and instrument", () => {
  const revKeys = visibleFilterKeys({
    filters: { supported: ["fy", "year", "quarter", "month", "division", "district", "sro", "article", "urbanRural", "channel", "propertyType"], hidden: ["geoLevel", "geoKey"] },
  });
  ["fy", "district", "sro", "article"].forEach((k) => expect(revKeys).toContain(k));
  const regKeys = visibleFilterKeys({
    filters: { supported: ["fy", "month", "division", "district", "sro", "article", "urbanRural", "propertyType", "landType", "channel", "gender", "ageGroup"], hidden: ["geoLevel", "geoKey"] },
  });
  ["fy", "district", "article", "urbanRural"].forEach((k) => expect(regKeys).toContain(k));
  expect(relatedMetricHref("REG-01", { fy: "2025-26", district: "Pune", extras: {} })).toContain("/metrics/REG-01");
});

test("SRV PEN CAP filter packs and operational panels", () => {
  const srvKeys = visibleFilterKeys({
    filters: { supported: ["fy", "division", "district", "sro", "slot", "channel", "officer", "serviceType"], hidden: ["geoLevel", "geoKey"] },
  });
  ["fy", "district", "sro", "slot", "serviceType"].forEach((k) => expect(srvKeys).toContain(k));
  const penKeys = visibleFilterKeys({
    filters: { supported: ["fy", "division", "district", "sro", "ageBucket", "officer"], hidden: ["geoLevel", "geoKey"] },
  });
  ["ageBucket", "officer"].forEach((k) => expect(penKeys).toContain(k));
  expect(panelEnabled({ page_modules: ["boxplot", "simulation", "heatmap"] }, "simulation")).toBe(true);
  expect(panelEnabled({ visuals: [{ visual_type: "boxplot" }] }, "boxplot")).toBe(true);
  expect(PILOT_METRICS["SRV-03"].kind).toBe("operational");
  expect(PILOT_METRICS["CAP-02"].mustFilters).toContain("slot");
  expect(src("pages", "MetricDetail.js")).toContain("MetricSimulation");
  expect(src("pages", "MetricDetail.js")).toContain("MetricBreachQueue");
  expect(src("pages", "MetricDetail.js")).not.toContain("ServiceDetail");
});

test("RSK NW filter packs and risk panels", () => {
  const rskKeys = visibleFilterKeys({
    filters: { supported: PILOT_METRICS["RSK-01"].mustFilters, hidden: ["geoLevel", "geoKey"] },
  });
  ["riskBand", "riskReason"].forEach((k) => expect(rskKeys).toContain(k));
  const nwKeys = visibleFilterKeys({
    filters: { supported: PILOT_METRICS["NW-01"].mustFilters, hidden: ["geoLevel", "geoKey"] },
  });
  ["network", "entityType"].forEach((k) => expect(nwKeys).toContain(k));
  expect(PILOT_METRICS["NW-01"].kind).toBe("network");
  expect(panelEnabled({ page_modules: ["network", "exceptions"] }, "network")).toBe(true);
  expect(src("pages", "MetricDetail.js")).toContain("MetricReviewQueue");
  expect(src("pages", "MetricDetail.js")).toContain("MetricNetworkPanel");
  expect(src("pages", "MetricDetail.js")).toContain("MetricReviewDecision");
  expect(src("pages", "MetricDetail.js")).toContain("MetricInvestigativeEvidence");
  expect(src("pages", "MetricDetail.js")).toContain("MetricAsrSimulation");
  expect(src("pages", "MetricDetail.js")).toContain("MetricPlatform");
  expect(src("pages", "MetricDetail.js")).toContain("MetricLineage");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("metric-lineage-chain");
  expect(src("pages", "MetricDetail.js")).not.toContain("CitizenDetail");
  expect(src("pages", "MetricDetail.js")).not.toContain("RiskDetail");
  expect(src("pages", "MetricDetail.js")).not.toContain("FraudDetail");
});

test("exceptions pager uses offset in URL and API total", () => {
  expect(parseExceptionsOffset(new URLSearchParams("offset=25"))).toBe(25);
  expect(parseExceptionsOffset(new URLSearchParams("fy=2025-26"))).toBe(0);
  const page = exceptionsPageState({ offset: 25, limit: 25, pageCount: 15, total: 40 });
  expect(page.canPrev).toBe(true);
  expect(page.canNext).toBe(false);
  expect(page.from).toBe(26);
  expect(page.to).toBe(40);
  expect(page.show).toBe(true);
  const next = applyFilterPatch("fy=2025-26&district=Pune&offset=25", "district", "Nagpur", ["fy", "district"]);
  expect(next.get("offset")).toBeNull();
  const keep = applyFilterPatch("fy=2025-26&offset=25", "offset", "50", ["fy"]);
  expect(keep.get("offset")).toBe("50");
  expect(src("pages", "MetricDetail.js")).toContain("MetricExceptions");
  expect(src("pages", "MetricDetail.js")).toContain("offset=${pageOffset}");
  expect(src("components", "metric", "MetricStates.js")).toContain("metric-exceptions-pager");
});

test("exception queues use CSS windowing not a virtualization library", () => {
  expect(src("components", "kit.js")).toContain("data-table-window");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("windowed");
  expect(src("components", "metric", "MetricRisk.js")).toContain("windowed");
  expect(src("components", "metric", "MetricOps.js")).toContain("windowed");
  const pkg = fs.readFileSync(path.join(__dirname, "..", "..", "package.json"), "utf8");
  expect(pkg).not.toContain("react-window");
  expect(pkg).not.toContain("@tanstack/react-virtual");
});

test("URL state preserves fy district compare_to", () => {
  const params = new URLSearchParams("fy=2025-26&district=Pune&compare_to=2024-25");
  const scope = readMetricSearch(params);
  expect(scope.fy).toBe("2025-26");
  expect(scope.district).toBe("Pune");
  expect(scope.compare_to).toBe("2024-25");
  const qs = metricQueryString(scope);
  expect(qs).toContain("fy=2025-26");
  expect(qs).toContain("district=Pune");
  expect(qs).toContain("compare_to=2024-25");
  expect(relatedMetricHref("REV-06", scope)).toContain("/metrics/REV-06");
  expect(relatedMetricHref("REV-06", scope)).toContain("district=Pune");
});

test("drill context is allowed beyond executive pages", () => {
  expect(isExecutivePath("/")).toBe(true);
  expect(isExecutivePath("/division")).toBe(true);
  expect(isExecutivePath("/district")).toBe(true);
  expect(isExecutivePath("/sro")).toBe(true);
  expect(isExecutivePath("/sro/workspaces/1")).toBe(true);
  expect(src("lib", "modules.js")).toContain("districtCommandPath");
  expect(src("lib", "modules.js")).toContain("sroCommandPath");
  expect(homePathForRole("DIG")).toBe("/division");
  expect(homePathForRole("JDR")).toBe("/district");
  expect(homePathForRole("SRO")).toBe("/sro");
  expect(homePathForRole("IGR-HQ")).toBe("/");
  expect(isDrillPath("/")).toBe(true);
  expect(isDrillPath("/metrics/REV-06")).toBe(true);
  expect(isDrillPath("/risk")).toBe(true);
  expect(isDrillPath("/office")).toBe(true);
  expect(isDrillPath("/citizen")).toBe(true);
  expect(isDrillPath("/asr")).toBe(true);
  expect(isDrillPath("/profile")).toBe(false);
});

test("SRO filter prefers code/label options", () => {
  const opts = filterOptions("sro", {
    sros: ["Pune SRO 1"],
    sro_options: [{ value: "PUN-019", label: "Pune SRO 1 (PUN-019)" }],
  });
  expect(opts[0].value).toBe("PUN-019");
});
