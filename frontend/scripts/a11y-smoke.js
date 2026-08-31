#!/usr/bin/env node
/**
 * Phase A4 a11y smoke — landmark / keyboard-path contract for key routes.
 * Complements eslint-plugin-jsx-a11y; browser axe can be layered when Playwright is available.
 */
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..", "src");
const MUST = [
  { file: "components/Layout.js", needles: ["Skip to main content", "main-content", "<main"] },
  { file: "components/Sidebar.js", needles: ["nav-executive-group", "executive-submenu", "nav-workspace-"] },
  { file: "components/InsightPack.js", needles: ["insight-pack", "insight-pack-insights", "insight-pack-recs", "insight-pack-actions", "insight-pack-open-"] },
  { file: "pages/Division.js", needles: ["division-district-table", "dig-open-metric-", "action-open-metric-"] },
  { file: "pages/District.js", needles: ["district-sro-table", "jdr-sro-metric-", "action-open-metric-"] },
  { file: "pages/Executive.js", needles: ["executive-tabs", "PageHeader", "kpi-revenue", "article-mix", "peer-benchmarks", "league-scatter", "movers-diverging", "district-ach-summary", "digest-watchlist-chart", "InsightPack"] },
  { file: "pages/Division.js", needles: ["division-header", "division-tabs", "kpi-revenue", "PageHeader", "division-urban-rural", "InsightPack"] },
  { file: "pages/District.js", needles: ["district-header", "district-tabs", "kpi-revenue", "PageHeader", "district-sro-table", "cc-ladder-parent", "InsightPack"] },
  { file: "pages/Sro.js", needles: ["sro-header", "sro-tabs", "kpi-revenue", "PageHeader", "sro-ops", "cc-ladder-parent", "InsightPack"] },
  { file: "components/Topbar.js", needles: ["role-switch", "preview-division", "preview-district"] },
  { file: "pages/DivisionWorkspaces.js", needles: ["div-ws-header", "PageHeader", "ws-kpi-", "div-ws-sro-table", "div-ws-pendency", "div-ws-funnel", "InsightPack"] },
  { file: "pages/DistrictWorkspaces.js", needles: ["dist-ws-header", "PageHeader", "ws-kpi-", "dist-ws-sro-table", "dist-ws-pendency", "dist-ws-funnel", "InsightPack"] },
  { file: "pages/SroWorkspaces.js", needles: ["sro-ws-header", "PageHeader", "ws-kpi-", "sro-ws-sro-table", "sro-ws-pendency", "sro-ws-funnel", "InsightPack"] },
  { file: "pages/MisRegister.js", needles: ["mis-register", "mis-filters", "mis-section-donut"] },
  { file: "components/MisFilters.js", needles: ["mis-filters"] },
  { file: "pages/ExecutiveWorkspaces.js", needles: ["exec-workspace-page", "PageHeader", "ws-geo-breakdown", "InsightPack", "spark={t.spark}"] },
  { file: "components/DrillInspector.js", needles: ["drill-inspector", "drill-breadcrumb", "tabIndex", "drill-spark"] },
  { file: "pages/WorkQueue.js", needles: ["testid", "PageHeader", "work-tabs", "sla-stage-hours", "cases-status-stack", "InsightPack"] },
  { file: "pages/MetricDetail.js", needles: ["metric-detail-page", "metric-filters", "MetricHero", "nextDrillAllowed", "safeReturnTo", "heatmapCellPatches", "MetricLinkedPair", "MetricNwTimeline", "scrollToEvidence"] },
  { file: "components/metric/MetricCharts.js", needles: ["metric-breakdown-spark", "metric-geo-spark", "metric-linked-pair", "metric-compare-peers", "metric-compare-league", "ScatterPlot"] },
  { file: "components/metric/MetricRisk.js", needles: ["metric-network-nodelink", "metric-nw-timeline"] },
  { file: "components/metric/MetricHeader.js", needles: ["metric-page-header", "grainBanners", "grainCrumbs", "metric-bullet", "metric-hero-status-chip"] },
  { file: "components/metric/MetricVisual.js", needles: ["metric-stacked", "StackedBar", "band_span", "SERIES_CAP"] },
  { file: "components/viz/Pareto.jsx", needles: ["referencePct"] },
  { file: "components/viz/RangeBar.jsx", needles: ["P50", "P90"] },
  { file: "components/viz/Funnel.jsx", needles: ["orderedStages", "screened"] },
  { file: "components/viz/Sankey.jsx", needles: ["conversion"] },
  { file: "components/viz/MatrixHeatmap.jsx", needles: ["show-more"] },
  { file: "components/viz/TrendChart.jsx", needles: ["isAnimationActive={false}"] },
  { file: "components/metric/MetricCharts.js", needles: ["metric-trend-prior-toggle", "metric-geography-frame", "refund_cases.stage"] },
  { file: "lib/metricLinks.js", needles: ["metric-crumb-state", "metric-crumb-division", "metric-crumb-district", "metric-crumb-sro"] },
  { file: "lib/metricGuardrails.js", needles: ["metric-collision-banner", "metric-pay01-banner", "metric-sys-banner", "metric-rsk04-banner"] },
  { file: "components/metric/MetricFilters.js", needles: ["metric-filters", "metric-filter-back", "metric-filter-clear", "metric-copy-link", "metric-filter-urbanRural", "metric-filter-channel"] },
  { file: "pages/Citizen.js", needles: ["nlp-themes", "citizen-experiments", "citizen-cohorts", "complaint-hotspots", "InsightPack", "citizen-header", "cz-friction", "citizen-alerts", "friction-view-stage", "CjModuleNav"] },
  { file: "components/citizen/CjModuleNav.js", needles: ["cj-module-nav", "cj-nav-M1", "cj-registry-link", "CJ_MODULE_HREF"] },
  { file: "pages/CitizenJourneyRegistry.js", needles: ["cj-registry-page", "cj-registry-table", "cj-registry-search", "cj-module-link-"] },
  { file: "pages/CitizenJourneyKpi.js", needles: ["cj-kpi-detail", "cj-kpi-back", "cj-hero-value", "cj-metric-filters"] },
  { file: "pages/CitizenJourneyExperience.js", needles: ["cj-experience-", "CjMetricFilters"] },
  { file: "pages/CitizenJourneyModuleRoute.js", needles: ["CitizenJourneyExperience", "EXPERIENCES", "Navigate"] },
  { file: "App.js", needles: ["citizen-journey/:experience", "CitizenJourneyModuleRoute"] },
  { file: "components/citizen/CjMetricFilters.js", needles: ["cj-metric-filters", "cj-filter-fy", "cj-filter-district", "cj-filter-clear"] },
  { file: "pages/Office.js", needles: ["overloaded-list", "sro-score-hist", "staffing-recs", "InsightPack"] },
  { file: "pages/Forecast.js", needles: ["hier-recon", "district-forecast-summary", "InsightPack"] },
  { file: "pages/Fraud.js", needles: ["entity-timeline", "networks-risk-summary", "InsightPack"] },
  { file: "pages/Risk.js", needles: ["risk-funnel", "risk_cases mart", "InsightPack"] },
  { file: "pages/AdminData.js", needles: ["dq-lineage", "dq-completeness", "dq-freshness", "catalog-completeness", "InsightPack"] },
  { file: "pages/Admin.js", needles: ["findings-severity", "users-role-donut", "InsightPack"] },
  { file: "pages/Asr.js", needles: ["zones-div-summary", "objections-status", "InsightPack"] },
  { file: "pages/Refund.js", needles: ["refund-age-hist", "InsightPack"] },
  { file: "pages/PendingLabs.js", needles: ["labs-header", "InsightPack"] },
  { file: "pages/Profile.js", needles: ["profile-header", "InsightPack"] },
  { file: "pages/PublicPortal.js", needles: ["public-csat", "public-csat-note", "public-revenue-trend", "public-district-rev"] },
  { file: "components/metric/MetricIntelligence.js", needles: ["exceptions-age-hist", "metric-export-xlsx", "metric-export-pdf", "metric-narrative-official", "metric-narrative-live", "metric-lineage-overlay-hold", "metric-lineage-certify-match", "metric-related-chip-", "relation_edges"] },
  { file: "components/metric/MetricStates.js", needles: ["metric-exceptions-pager", "metric-exceptions-prev", "metric-exceptions-next", "metric-exceptions-first-breach", "metric-unauthorized-home"] },
  { file: "components/metric/MetricPlatform.js", needles: ["metric-platform-deps", "NodeLink"] },
  { file: "components/viz/ChartFrame.jsx", needles: ['role="img"', "chart-mode-table"] },
  { file: "components/metric/MetricExperience.js", needles: ["metric-journey-sankey", "metric-journey-languages", "journeyStageFromSankey"] },
  { file: "components/MaharashtraMap.js", needles: ["map-tooltip", "clipToPoints", "Select", "tabIndex", "onKeyDown"] },
  { file: "components/viz/Sankey.jsx", needles: ["testid}-link-"] },
  { file: "components/kit.js", needles: ["data-table-window", "sticky top-0", "kpi-spark", "SparkCell"] },
];

let failed = 0;
for (const rule of MUST) {
  const p = path.join(ROOT, rule.file);
  if (!fs.existsSync(p)) {
    console.error("FAIL missing", rule.file);
    failed++;
    continue;
  }
  const text = fs.readFileSync(p, "utf8");
  const missing = rule.needles.filter((n) => !text.includes(n));
  if (missing.length) {
    console.error("FAIL", rule.file, "missing", missing.join(", "));
    failed++;
  } else {
    console.log("OK", rule.file);
  }
}

const kit = fs.readFileSync(path.join(ROOT, "components/kit.js"), "utf8");
if (!kit.includes("tabIndex") || !kit.includes("onKeyDown") || !kit.includes("kpi-selected")) {
  console.error("FAIL kit.js keyboard / selected KPI path");
  failed++;
} else {
  console.log("OK kit.js keyboard Trace");
}

const exec = fs.readFileSync(path.join(ROOT, "pages/Executive.js"), "utf8");
if (!exec.includes("onExplain") || !exec.includes("setSlice(\"article\"")) {
  console.error("FAIL Executive.js KPI drill or pie slice wiring");
  failed++;
} else {
  console.log("OK Executive.js drill wiring");
}

if (failed) process.exit(1);
console.log("a11y-smoke PASS");
