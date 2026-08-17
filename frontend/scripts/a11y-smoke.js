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
  { file: "pages/Executive.js", needles: ["executive-tabs", "PageHeader", "kpi-revenue", "article-mix", "KPI Register"] },
  { file: "pages/MisRegister.js", needles: ["mis-register", "mis-filters"] },
  { file: "components/MisFilters.js", needles: ["mis-filters"] },
  { file: "pages/ExecutiveWorkspaces.js", needles: ["exec-workspace-page", "PageHeader", "ws-geo-breakdown"] },
  { file: "components/DrillInspector.js", needles: ["drill-inspector", "drill-breadcrumb", "tabIndex"] },
  { file: "pages/WorkQueue.js", needles: ["testid", "PageHeader", "work-tabs"] },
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
