import fs from "fs";
import path from "path";
import {
  PILOT_METRICS,
  applyFilterPatch,
  breakdownClickPatch,
  heatmapCellPatches,
  heatmapColKey,
  histogramBucketPatch,
  mixSlicePatch,
  scatterZoneCode,
  journeyStageFromSankey,
  safeReturnTo,
  applicableHeroFields,
  clearMetricFilters,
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
  stripHiddenFilterKeys,
  visibleFilterKeys,
  withDefaultFy,
} from "./metricQuery";
import { grainCrumbs, hqPreviewGrain, metricHref, relatedMetricHref } from "./metricLinks";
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
  expect(district.get("geoLevel")).toBeNull();
  expect(district.get("geoKey")).toBeNull();
  expect(readMetricSearch(district).geoLevel).toBe("district");
  expect(readMetricSearch(district).geoKey).toBe("Pune");

  const sro = applyFilterPatch(district, "sro", "Haveli-1", ["fy", "district", "sro"]);
  expect(sro.toString()).toContain("sro=Haveli-1");
  expect(sro.get("geoLevel")).toBeNull();
  expect(readMetricSearch(sro).geoLevel).toBe("sro");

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
    "REV-06": ["fy", "month", "division", "district", "sro", "article", "landType", "channel", "urbanRural"],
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
    extras: { channel: "Online", ageBucket: "8–30", riskBand: "High" },
  });
  expect(href.startsWith("/metrics/REV-05?")).toBe(true);
  expect(href).toContain("fy=2025-26");
  expect(href).toContain("district=Pune");
  expect(href).toContain("channel=Online");
  expect(href).toContain("ageBucket=8");
  expect(href).toContain("riskBand=High");
  expect(href).not.toContain("geoLevel=");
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
  expect(panelEnabled({ visuals: [{ visual_type: "made_up_chart" }] }, "trend")).toBe(false);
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

test("phase 1 rank stays bar; mix may use donut", () => {
  const charts = src("components", "metric", "MetricCharts.js");
  const drivers = charts.slice(charts.indexOf("export function MetricDrivers"), charts.indexOf("export function MetricComparison"));
  expect(drivers).toContain("DivergingBar");
  expect(drivers).toContain("Pareto");
  expect(drivers).not.toContain("Donut");
  const mix = charts.slice(charts.indexOf("export function MetricMix"), charts.indexOf("export function MetricHeatmap"));
  expect(mix).toContain("Donut");
  expect(src("pages", "MetricDetail.js")).toContain("nextDrillAllowed");
  expect(src("pages", "MetricDetail.js")).toContain('rec?.family !== "SYS"');
});

test("phase 2 URL grain, hidden keys, clear, HQ preview", () => {
  const dirty = stripHiddenFilterKeys("fy=2025-26&geoLevel=district&geoKey=Pune&district=Pune&week=12", {
    supported: ["fy", "district"],
    hidden: ["geoLevel", "geoKey"],
  });
  expect(dirty.get("geoLevel")).toBeNull();
  expect(dirty.get("geoKey")).toBeNull();
  expect(dirty.get("district")).toBe("Pune");
  expect(dirty.get("week")).toBeNull();

  const cleared = clearMetricFilters("fy=2024-25&district=Pune&offset=25&article=Sale");
  expect(cleared.get("fy")).toBe("2024-25");
  expect(cleared.get("offset")).toBeNull();
  expect(cleared.get("district")).toBeNull();

  const preview = hqPreviewGrain({
    user: { role: "IGR-HQ" },
    role: "DIG",
    previewDivision: "Nagpur",
  });
  expect(preview.division).toBe("Nagpur");
  expect(metricHref("REV-06", preview)).toContain("division=Nagpur");
  expect(metricHref("REV-06", preview)).not.toContain("geoLevel=");

  expect(src("components", "metric", "MetricFilters.js")).toContain("metric-filter-urbanRural");
  expect(src("components", "metric", "MetricFilters.js")).toContain("metric-filter-channel");
  expect(src("components", "metric", "MetricFilters.js")).toContain("metric-filter-clear");
  expect(src("components", "metric", "MetricFilters.js")).toContain("metric-copy-link");
  expect(src("pages", "MetricDetail.js")).toContain('rec?.family === "CAP"');
  expect(src("pages", "MetricDetail.js")).toContain("MetricAsrSimulation");
  expect(src("components", "metric", "MetricStates.js")).toContain("metric-unauthorized-home");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("metricQueryString(scope, scope.extras)");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("prevQs");
});

test("phase 3 drill crumbs, returnTo, SRO code, heatmap cols", () => {
  expect(safeReturnTo("/division?fy=2025-26")).toBe("/division?fy=2025-26");
  expect(safeReturnTo("//evil")).toBe("");
  expect(safeReturnTo("https://evil.example")).toBe("");

  const kept = stripHiddenFilterKeys("fy=2025-26&returnTo=%2Fdivision&geoLevel=district", {
    supported: ["fy", "district"],
    hidden: ["geoLevel", "geoKey"],
  });
  expect(kept.get("returnTo")).toBe("/division");
  expect(kept.get("geoLevel")).toBeNull();

  const cleared = clearMetricFilters("fy=2025-26&district=Pune&returnTo=%2F");
  expect(cleared.get("returnTo")).toBe("/");

  const crumbs = grainCrumbs({
    metricId: "REV-06",
    family: "REV",
    scope: { fy: "2025-26", division: "Pune", district: "Pune", sro: "PUN-019" },
    returnTo: "/",
  });
  expect(crumbs.map((c) => c.testid)).toEqual([
    "metric-crumb-home", "metric-crumb-state", "metric-crumb-division", "metric-crumb-district", "metric-crumb-sro",
  ]);
  expect(crumbs.find((c) => c.key === "district").to).toContain("district=Pune");
  expect(crumbs.find((c) => c.key === "district").to).not.toContain("sro=");

  const sroClick = breakdownClickPatch({
    dimension: "sro",
    nextLevel: "sro",
    row: { name: "Haveli 1", code: "PUN-019" },
  });
  expect(sroClick).toEqual({ key: "sro", value: "PUN-019" });

  const bandClick = breakdownClickPatch({ dimension: "riskBand", row: { name: "High" } });
  expect(bandClick).toEqual({ key: "riskBand", value: "High" });

  expect(heatmapColKey("PEN", "age")).toBe("ageBucket");
  expect(heatmapColKey("RSK")).toBe("riskReason");
  expect(heatmapColKey("NW")).toBe("severity");
  expect(src("components", "metric", "MetricVisual.js")).toContain("colKey");
  expect(src("pages", "MetricDetail.js")).toContain("safeReturnTo");
  expect(src("pages", "MetricDetail.js")).toContain("heatmapCellPatches");
  expect(src("components", "MaharashtraMap.js")).toContain("clipToPoints");
  expect(src("components", "MaharashtraMap.js")).toContain("map-tooltip");
  expect(src("components", "viz", "Sankey.jsx")).toContain("stage: r.from");
  expect(src("components", "viz", "Donut.jsx")).toContain("percentLabels");
  expect(metricHref("REV-06", { fy: "2025-26" }, { returnTo: "/division" })).toContain("returnTo=%2Fdivision");

  const revHeat = heatmapCellPatches("REV", { district: "Pune", article: "Sale" }, "article");
  expect(revHeat).toEqual([
    { key: "district", value: "Pune" },
    { key: "article", value: "Sale" },
  ]);
  const heatFromCol = heatmapCellPatches("REG", { row: "Nagpur", col: "Gift" }, "article");
  expect(heatFromCol).toEqual([
    { key: "district", value: "Nagpur" },
    { key: "article", value: "Gift" },
  ]);
  expect(heatmapCellPatches("NW", { district: "Pune", col: "High" }, "severity")).toEqual([
    { key: "district", value: "Pune" },
  ]);

  expect(histogramBucketPatch("age_buckets", "8–30", "PEN")).toEqual({ key: "ageBucket", value: "8–30" });
  expect(histogramBucketPatch("histogram", "80-90", "RSK")).toEqual({ key: "riskBand", value: "High" });
  expect(histogramBucketPatch("histogram", "50-60", "NW")).toEqual({ key: "riskBand", value: "Medium" });
  expect(histogramBucketPatch("histogram", "0-10", "RSK")).toEqual({ key: "riskBand", value: "Low" });
  expect(histogramBucketPatch("wait_histogram", "0–15", "SRV")).toBeNull();
  expect(histogramBucketPatch("quintile", "Q1", "REV")).toBeNull();
  expect(histogramBucketPatch("histogram", "0-10", "ASR")).toBeNull();

  expect(mixSlicePatch("article", { name: "Sale" })).toEqual({ key: "article", value: "Sale" });
  expect(mixSlicePatch("property", { driver: "Residential" })).toEqual({ key: "propertyType", value: "Residential" });
  expect(mixSlicePatch("article", { name: "Other" })).toBeNull();
  expect(scatterZoneCode({ payload: { zone_code: "PUN-Z1" } })).toBe("PUN-Z1");
  expect(scatterZoneCode({ zone: "NGP-Z2" })).toBe("NGP-Z2");
  expect(journeyStageFromSankey({ from: "Apply", to: "Pay", stage: "Apply" })).toBe("Apply");

  expect(src("components", "metric", "MetricVisual.js")).toContain("StackedBar");
  expect(src("components", "metric", "MetricVisual.js")).toContain("band_span");
  expect(src("components", "metric", "MetricVisual.js")).toContain("SERIES_CAP");
  expect(src("components", "metric", "MetricCharts.js")).toContain("DivergingBar");
  expect(src("components", "metric", "MetricCharts.js")).toContain("referencePct={80}");
  expect(src("components", "viz", "Pareto.jsx")).toContain("referencePct");
  expect(src("components", "viz", "RangeBar.jsx")).toContain("P50");
  expect(src("components", "viz", "RangeBar.jsx")).toContain("P90");
  expect(src("components", "viz", "Funnel.jsx")).toContain("orderedStages");
  expect(src("components", "viz", "Waterfall.jsx")).toContain("orderedStages");
  expect(src("components", "viz", "Sankey.jsx")).toContain("% conversion");
  expect(src("components", "metric", "MetricHeader.js")).toContain("metric-bullet");
  expect(src("components", "metric", "MetricCharts.js")).toContain("screened");

  // P6 — hero identity / lineage / chart chrome
  expect(src("components", "metric", "MetricHeader.js")).toContain("metric-hero-status-chip");
  expect(src("components", "metric", "MetricCharts.js")).toContain("metric-trend-prior-toggle");
  expect(src("components", "metric", "MetricStates.js")).toContain("metric-exceptions-first-breach");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("metric-lineage-overlay-hold");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("metric-lineage-certify-match");
  expect(src("components", "viz", "MatrixHeatmap.jsx")).toContain("show-more");
  expect(src("components", "viz", "TrendChart.jsx")).toContain("isAnimationActive={false}");
  expect(src("components", "viz", "Donut.jsx")).toContain("isAnimationActive={false}");
  expect(src("components", "metric", "MetricCharts.js")).toContain("metric-geography-frame");

  // P7 — related chains + family funnels
  expect(relatedMetricHref("CAP-02", { fy: "2025-26", sro: "PUN-019", district: "Pune" })).toContain("sro=PUN-019");
  expect(relatedMetricHref("SRV-04", { fy: "2025-26", sro: "PUN-019", district: "Pune" })).toContain("sro=PUN-019");
  expect(relatedMetricHref("REV-09", {
    fy: "2025-26", district: "Pune", extras: { article: "Sale" },
  })).toContain("article=Sale");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("metric-related-chip-");
  expect(src("components", "metric", "MetricIntelligence.js")).toContain("relation_edges");
  expect(src("components", "metric", "MetricPlatform.js")).toContain("NodeLink");
  expect(src("pages", "MetricDetail.js")).toContain('family !== "SYS"');
  expect(src("pages", "Risk.js")).toContain("risk_cases mart");
  expect(src("components", "metric", "MetricCharts.js")).toContain("refund_cases.stage");
});

test("phase 9 last-mile evidence patches and linked pair", () => {
  expect(breakdownClickPatch({
    dimension: "officer",
    nextLevel: "officer",
    row: { name: "Officer A", officer: "OFF-12" },
  })).toEqual({ key: "officer", value: "OFF-12" });
  expect(breakdownClickPatch({
    dimension: "qualityDimension",
    nextLevel: "qualityDimension",
    row: { name: "party_name" },
  })).toEqual({ key: "qualityDimension", value: "party_name" });
  expect(breakdownClickPatch({
    dimension: "article",
    nextLevel: "transaction",
    row: { name: "Sale" },
  })).toEqual({ key: "article", value: "Sale" });
  expect(breakdownClickPatch({
    dimension: "comparable",
    nextLevel: "comparable",
    row: { name: "Zone A" },
  })).toBeNull();

  expect(src("pages", "MetricDetail.js")).toContain("scrollToEvidence");
  expect(src("pages", "MetricDetail.js")).toContain("MetricLinkedPair");
  expect(src("pages", "MetricDetail.js")).toContain("MetricNwTimeline");
  expect(src("components", "metric", "MetricCharts.js")).toContain("metric-linked-pair");
  expect(src("components", "metric", "MetricCharts.js")).toContain("SparkCell");
  expect(src("components", "metric", "MetricCharts.js")).toContain("metric-compare-peers");
  expect(src("components", "metric", "MetricRisk.js")).toContain("metric-network-nodelink");
  expect(src("components", "metric", "MetricRisk.js")).toContain("investigationStatus");
});

test("phase 10 hardening patches and holds", () => {
  expect(heatmapCellPatches("DQA", { district: "Pune", article: "party_name" })).toEqual([
    { key: "district", value: "Pune" },
    { key: "qualityDimension", value: "party_name" },
  ]);
  expect(src("components", "MaharashtraMap.js")).toContain('role={onSelect && row ? "button"');
  expect(src("components", "MaharashtraMap.js")).toContain("onKeyDown");
  expect(src("components", "metric", "MetricCharts.js")).toContain("metric-compare-league");
  expect(src("components", "kit.js")).toContain("kpi-spark");
  expect(src("pages", "ExecutiveWorkspaces.js")).toContain("spark={t.spark}");
  const e2e = fs.readFileSync(path.join(__dirname, "..", "..", "e2e", "03-metric-path.spec.js"), "utf8");
  expect(e2e).toContain("map-district-Pune");
  expect(e2e).toContain("metric-heatmap-grid");
});
