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
  { file: "pages/Executive.js", needles: ["executive-tabs", "PageHeader", "kpi-revenue", "article-mix", "KPI Register", "peer-benchmarks", "league-scatter", "movers-diverging", "district-ach-summary", "digest-watchlist-chart"] },
  { file: "pages/Division.js", needles: ["division-header", "division-tabs", "kpi-revenue", "PageHeader", "division-urban-rural"] },
  { file: "pages/District.js", needles: ["district-header", "district-tabs", "kpi-revenue", "PageHeader", "district-sro-table", "cc-ladder-parent"] },
  { file: "pages/Sro.js", needles: ["sro-header", "sro-tabs", "kpi-revenue", "PageHeader", "sro-ops", "cc-ladder-parent"] },
  { file: "components/Topbar.js", needles: ["role-switch", "preview-division", "preview-district"] },
  { file: "pages/DivisionWorkspaces.js", needles: ["div-ws-header", "PageHeader", "ws-kpi-", "div-ws-sro-table", "div-ws-pendency", "div-ws-funnel"] },
  { file: "pages/DistrictWorkspaces.js", needles: ["dist-ws-header", "PageHeader", "ws-kpi-", "dist-ws-sro-table", "dist-ws-pendency", "dist-ws-funnel"] },
  { file: "pages/SroWorkspaces.js", needles: ["sro-ws-header", "PageHeader", "ws-kpi-", "sro-ws-sro-table", "sro-ws-pendency", "sro-ws-funnel"] },
  { file: "pages/MisRegister.js", needles: ["mis-register", "mis-filters", "mis-section-donut"] },
  { file: "components/MisFilters.js", needles: ["mis-filters"] },
  { file: "pages/ExecutiveWorkspaces.js", needles: ["exec-workspace-page", "PageHeader", "ws-geo-breakdown"] },
  { file: "components/DrillInspector.js", needles: ["drill-inspector", "drill-breadcrumb", "tabIndex", "drill-spark"] },
  { file: "pages/WorkQueue.js", needles: ["testid", "PageHeader", "work-tabs", "sla-stage-hours", "cases-status-stack"] },
  { file: "pages/MetricDetail.js", needles: ["metric-detail-page", "metric-filters", "MetricHero"] },
  { file: "components/metric/MetricFilters.js", needles: ["metric-filters", "metric-filter-back"] },
  { file: "pages/Citizen.js", needles: ["nlp-themes", "citizen-experiments", "citizen-cohorts", "complaint-hotspots"] },
  { file: "pages/Office.js", needles: ["overloaded-list", "sro-score-hist", "staffing-recs"] },
  { file: "pages/Forecast.js", needles: ["hier-recon", "district-forecast-summary"] },
  { file: "pages/Fraud.js", needles: ["entity-timeline", "networks-risk-summary"] },
  { file: "pages/Risk.js", needles: ["recovery-funnel", "risk-queue-hist"] },
  { file: "pages/AdminData.js", needles: ["dq-lineage", "dq-completeness", "dq-freshness", "catalog-completeness"] },
  { file: "pages/Admin.js", needles: ["findings-severity", "users-role-donut"] },
  { file: "pages/Asr.js", needles: ["zones-div-summary", "objections-status"] },
  { file: "pages/Refund.js", needles: ["refund-age-hist"] },
  { file: "pages/PublicPortal.js", needles: ["public-csat", "public-revenue-trend", "public-district-rev"] },
  { file: "components/metric/MetricIntelligence.js", needles: ["exceptions-age-hist", "metric-export-xlsx", "metric-export-pdf", "metric-narrative-official", "metric-narrative-live"] },
  { file: "components/metric/MetricStates.js", needles: ["metric-exceptions-pager", "metric-exceptions-prev", "metric-exceptions-next"] },
  { file: "components/viz/ChartFrame.jsx", needles: ['role="img"', "chart-mode-table"] },
  { file: "components/metric/MetricExperience.js", needles: ["metric-journey-sankey", "metric-journey-languages"] },
  { file: "components/kit.js", needles: ["data-table-window", "sticky top-0"] },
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
