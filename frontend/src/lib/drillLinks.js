/** Metric ↔ visual links for Command Centre drill-down. */

export const OVERVIEW_KPI_METRICS = {
  net_revenue_cr: "REV-06",
  achievement: "REV-08",
  registrations: "REG-01",
  online_share: "SRV-10",
  sla_compliance: "SRV-03",
  pendency: "PEN-01",
  risk_index: "RSK-03",
  availability: "SYS-01",
};

export const SYSTEM_TO_METRIC = {
  "i-SARITA Registration": "SYS-01",
  "Payments / Treasury": "PAY-01",
  "e-ASR / GIS": "SYS-03",
  "CRM / Appointments": "CIT-07",
};

export const METRIC_RELATED_TAB = {
  "REV-01": "revenue", "REV-02": "revenue", "REV-03": "revenue", "REV-04": "revenue",
  "REV-05": "revenue", "REV-06": "revenue", "REV-07": "revenue", "REV-08": "revenue",
  "REV-09": "revenue", "REV-10": "revenue", "REV-11": "revenue", "REV-12": "revenue",
  "REV-13": "revenue",
  "REG-01": "league", "REG-02": "league", "REG-03": "league", "REG-04": "league",
  "REG-05": "geo", "REG-06": "geo", "REG-07": "geo", "REG-10": "geo",
  "PEN-01": "actions", "PEN-02": "actions", "PEN-03": "actions", "PEN-06": "actions",
  "RSK-01": "geo", "RSK-02": "geo", "RSK-03": "geo", "RSK-04": "actions",
  "SYS-01": "overview", "SYS-02": "overview", "SYS-03": "overview",
  "SRV-03": "overview", "SRV-10": "overview",
};

export const ACTION_METRIC = {
  "Revenue Gap": "REV-08",
  "REV-08": "REV-08",
  "REV-06": "REV-06",
  "REV-09": "REV-09",
  "REV-10": "REV-10",
  "PEN-01": "PEN-01",
  "PEN-07": "PEN-07",
  "PEN-08": "PEN-08",
  "RSK-03": "RSK-03",
  "RSK-04": "RSK-04",
  "SRV-03": "SRV-03",
  "SRV-04": "SRV-04",
  "CAP-02": "CAP-02",
  "CAP-06": "CAP-06",
  "NW-02": "NW-02",
  "CIT-05": "CIT-05",
  "ZONE-02": "ZONE-02",
};

/** Map legacy action labels / free text to a catalog metric id. */
export function resolveActionMetric(raw, fallback = "REV-08") {
  if (!raw) return fallback;
  const key = String(raw).trim();
  if (ACTION_METRIC[key]) return ACTION_METRIC[key];
  if (/^[A-Z]{2,5}-\d{2}$/.test(key)) return key;
  return fallback;
}

export function relatedTab(metricId) {
  if (!metricId) return "overview";
  const prefix = metricId.slice(0, 3);
  if (METRIC_RELATED_TAB[metricId]) return METRIC_RELATED_TAB[metricId];
  if (prefix === "REV") return "revenue";
  if (prefix === "REG") return "league";
  if (prefix === "PEN" || prefix === "RSK") return "actions";
  if (prefix === "SYS") return "overview";
  return "overview";
}

export function workspaceDeepLink(metricId, district) {
  const qs = new URLSearchParams();
  if (metricId) qs.set("metric", metricId);
  if (district) qs.set("district", district);
  const q = qs.toString();
  return q ? `/?${q}` : "/";
}
