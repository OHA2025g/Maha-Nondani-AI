/** URL helpers for governed metric intelligence pages. */

import { DEFAULT_FY } from "./metricQuery";
import { useDrillOptional } from "./drillContext";

export function metricHref(metricId, drill = {}, extra = {}) {
  if (!metricId) return "/";
  const qs = new URLSearchParams();
  const fy = extra.fy || drill.fy;
  const geoLevel = extra.geoLevel || drill.geoLevel;
  const geoKey = extra.geoKey || drill.geoKey;
  const division = extra.division || drill.division;
  const district = extra.district || drill.district;
  const sro = extra.sro || (geoLevel === "sro" ? geoKey : null);
  if (fy) qs.set("fy", fy);
  if (geoLevel && geoLevel !== "state") qs.set("geoLevel", geoLevel);
  if (geoKey && geoKey !== "Maharashtra") qs.set("geoKey", geoKey);
  if (division) qs.set("division", division);
  if (district) qs.set("district", district);
  if (sro) qs.set("sro", sro);
  const slices = extra.slices || drill.slices || {};
  Object.entries(slices).forEach(([k, v]) => {
    if (v != null && v !== "") qs.set(k, String(v));
  });
  Object.entries(extra).forEach(([k, v]) => {
    if (["fy", "geoLevel", "geoKey", "division", "district", "sro", "slices"].includes(k)) return;
    if (v != null && v !== "") qs.set(k, String(v));
  });
  const q = qs.toString();
  return `/metrics/${encodeURIComponent(metricId)}${q ? `?${q}` : ""}`;
}

export function relatedMetricHref(metricId, scope = {}) {
  return metricHref(metricId, {
    fy: scope.fy || DEFAULT_FY,
    geoLevel: scope.geoLevel,
    geoKey: scope.geoKey,
    division: scope.division,
    district: scope.district,
    sro: scope.sro,
    slices: {
      article: scope.article,
      urbanRural: scope.urbanRural,
    },
  }, {
    compare_to: scope.compare_to,
    dimension: scope.dimension,
    period: scope.period,
  });
}

export function useMetricHref() {
  const drill = useDrillOptional() || {};
  return (metricId, extra = {}) => metricHref(metricId, drill, extra);
}

export const DASHBOARD_KPI_IDS = {
  forecast: {
    revenue_ytd: "REV-06",
    fy_forecast: "REV-10",
    expected_gap: "REV-09",
    target_probability: "REV-08",
  },
  risk: {
    screened: "RSK-01",
    high_risk_cases: "RSK-04",
    reviewable_exposure_cr: "RSK-02",
    high_risk_precision: "RSK-05",
    avg_review_days: "RSK-09",
    false_positive_rate: "RSK-08",
    confirmed_cases: "RSK-06",
    queue: "RSK-04",
  },
  fraud: {
    active_leads: "NW-01",
    critical: "NW-02",
    cross_district: "NW-05",
    exposure_cr: "NW-07",
    parties_connected: "NW-03",
    properties_connected: "NW-03",
    conversion_rate: "NW-08",
    false_network_rate: "NW-06",
  },
  office: {
    total_sros: "CAP-07",
    avg_wait_min: "SRV-04",
    capacity_utilisation: "CAP-02",
    first_time_right: "SRV-02",
    completion_rate: "SRV-01",
    backlog: "PEN-01",
    overloaded_offices: "CAP-06",
    no_show_rate: "SRV-07",
  },
  refund: {
    pending_cases: "PEN-07",
    pending_amount_cr: "PEN-07",
    sla_compliance: "SRV-03",
    over_90_days: "PEN-08",
    avg_disposal_days: "PEN-04",
    approved_unpaid_cr: "PEN-07",
    breach_rate: "PEN-10",
    register: "PEN-07",
  },
  citizen: {
    journey_starts: "REG-08",
    completion_rate: "SRV-01",
    abandonment_rate: "CIT-05",
    first_time_right: "SRV-02",
    avg_journey_days: "SRV-11",
    digital_completion: "SRV-10",
    effort_index: "CIT-06",
    csat: "CIT-03",
  },
  asr: {
    total_zones: "AREA-04",
    avg_divergence: "ZONE-02",
    revise_up: "ZONE-02",
    revise_down: "PEER-03",
    avg_appreciation: "AREA-04",
    total_transactions: "REG-01",
    avg_confidence: "PEER-03",
    zonecount: "AREA-04",
  },
};
