/** Phase 1 metric-page guardrails. Does not invent catalog IDs or formulas. */

const INVENTED_CATALOG = /^(DIV|DIST)-\d+/i;
const INVENTED_SRO_NUMERIC = /^SRO-\d+/i;

export function isInventedCatalogId(value) {
  const id = String(value || "").trim();
  if (!id) return false;
  return INVENTED_CATALOG.test(id) || INVENTED_SRO_NUMERIC.test(id);
}

export function omitEmptyBuckets(rows, countKey = "count") {
  return (rows || []).filter((r) => Number(r?.[countKey] || 0) > 0);
}

export function observedSeries(rows, valueKey = "value") {
  return (rows || []).filter((r) => r?.[valueKey] != null && r[valueKey] !== "");
}

export function emptyStateLabel(scope) {
  if (scope?.sro) return "No data for this office. Change office or drill out.";
  return "No data for this scope. Change a filter or drill out.";
}

export function nextDrillAllowed(family, next, value) {
  if (!next) return false;
  if (next === "week") return false;
  if (isInventedCatalogId(value)) return false;
  if (family === "SYS" && next !== "system") return false;
  if (family === "PEAK" && !["state", "district", "month"].includes(next)) return false;
  return true;
}

export function grainBanners(metric) {
  const id = metric?.id;
  const family = metric?.family;
  const notes = metric?.grain_notes || [];
  const banners = [];
  if (metric?.collision) {
    banners.push({
      testid: "metric-collision-banner",
      text: metric.collision.canonical_decision
        || metric.collision.collision_migration
        || "This ID has a governed meaning conflict. Do not rename it silently.",
    });
  }
  if (metric?.overlay_hold) {
    banners.push({
      testid: "metric-overlay-hold-banner",
      text: `${id} overlay is on hold. Certify/catalog values stay on the metric page.`,
    });
  }
  notes.forEach((text) => {
    let testid = null;
    if (/PAY-01/.test(text)) testid = "metric-pay01-banner";
    else if (/Shared statewide|SYS-01|connector/.test(text)) testid = "metric-sys-banner";
    else if (/Dual-read|RSK-04/.test(text)) testid = "metric-rsk04-banner";
    else if (/ASR grain/.test(text)) testid = "metric-asr-banner";
    else if (/Peak drill|Week is not/.test(text)) testid = "metric-peak-banner";
    if (testid && !banners.some((b) => b.testid === testid)) banners.push({ testid, text });
  });
  if (id === "PAY-01" && !banners.some((b) => b.testid === "metric-pay01-banner")) {
    banners.push({
      testid: "metric-pay01-banner",
      text: "PAY-01 is Challans Generated (count). Do not overlay MIS ₹ Cr.",
    });
  }
  if ((family === "SYS" || id === "SYS-01") && !banners.some((b) => b.testid === "metric-sys-banner")) {
    banners.push({
      testid: "metric-sys-banner",
      text: "Shared statewide. Drill only to connector/system — not district or SRO.",
    });
  }
  return banners;
}
