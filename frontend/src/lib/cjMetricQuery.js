/** Citizen Journey KPI URL state and helpers. */

export const CJ_DEFAULT_FY = "2025-26";

export const CJ_FILTER_KEYS = [
  "fy", "dateFrom", "dateTo", "division", "district", "sro", "service",
  "documentCategory", "journeyStage", "language", "channel", "device",
  "browser", "os", "paymentMethod", "journeyOutcome", "citizenCohort",
  "appointmentType", "issueCategory", "releaseVersion", "experimentVariant",
  "dimension", "returnTo",
];

export function cjKpiPath(kpiId) {
  return `/citizen-journey/kpi/${encodeURIComponent(kpiId)}`;
}

export function readCjSearch(params) {
  const extras = {};
  CJ_FILTER_KEYS.forEach((k) => {
    const v = params.get(k);
    if (v) extras[k] = v;
  });
  return {
    fy: params.get("fy") || CJ_DEFAULT_FY,
    extras,
  };
}

export function cjQueryString(scope) {
  const p = new URLSearchParams();
  if (scope.fy) p.set("fy", scope.fy);
  Object.entries(scope.extras || {}).forEach(([k, v]) => {
    if (v) p.set(k, v);
  });
  return p.toString();
}

export function withDefaultCjFy(params) {
  const p = new URLSearchParams(params);
  if (!p.get("fy")) p.set("fy", CJ_DEFAULT_FY);
  return p;
}

export function applyCjFilter(params, key, value) {
  const p = new URLSearchParams(params);
  if (!value) p.delete(key);
  else p.set(key, value);
  return p;
}

export function formatCjValue(value, unit) {
  if (value == null || value === "") return "—";
  if (unit === "%") return `${Number(value).toFixed(1)}%`;
  if (unit === "count") return Number(value).toLocaleString("en-IN");
  if (unit === "per 1k") return `${Number(value).toFixed(1)} / 1k`;
  if (unit === "score") return Number(value).toFixed(1);
  return `${value}${unit && unit !== "context" ? ` ${unit}` : ""}`;
}

export function statusTone(status) {
  if (status === "on_track") return "success";
  if (status === "warning" || status === "at_risk") return "warning";
  if (status === "critical") return "danger";
  return "muted";
}
