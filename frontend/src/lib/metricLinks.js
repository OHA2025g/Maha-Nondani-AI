/** URL helpers for governed metric intelligence pages. */

import { DEFAULT_FY, safeReturnTo } from "./metricQuery";
import { useDrillOptional } from "./drillContext";
import { useAuth } from "../context/AuthContext";
import { useLocation } from "react-router-dom";

export function hqPreviewGrain(auth) {
  if (!auth || auth.user?.role !== "IGR-HQ") return {};
  const role = auth.role;
  if (role === "DIG" && auth.previewDivision) {
    return { division: auth.previewDivision, geoLevel: "division", geoKey: auth.previewDivision };
  }
  if (role === "JDR" && auth.previewDistrict) {
    return {
      division: auth.previewDivision,
      district: auth.previewDistrict,
      geoLevel: "district",
      geoKey: auth.previewDistrict,
    };
  }
  if (role === "SRO" && auth.previewDistrict) {
    const sro = auth.previewOffice || auth.previewDistrict;
    return {
      division: auth.previewDivision,
      district: auth.previewDistrict,
      sro,
      geoLevel: "sro",
      geoKey: sro,
    };
  }
  return {};
}

export function metricHref(metricId, drill = {}, extra = {}) {
  if (!metricId) return "/";
  const qs = new URLSearchParams();
  const fy = extra.fy || drill.fy;
  const division = extra.division || drill.division;
  const district = extra.district || drill.district;
  const sro = extra.sro || drill.sro || (drill.geoLevel === "sro" ? drill.geoKey : null);
  if (fy) qs.set("fy", fy);
  if (division) qs.set("division", division);
  if (district) qs.set("district", district);
  if (sro) qs.set("sro", sro);
  const slices = extra.slices || drill.slices || {};
  Object.entries(slices).forEach(([k, v]) => {
    if (k === "geoLevel" || k === "geoKey") return;
    if (v != null && v !== "") qs.set(k, String(v));
  });
  Object.entries(extra).forEach(([k, v]) => {
    if (["fy", "geoLevel", "geoKey", "division", "district", "sro", "slices"].includes(k)) return;
    if (k === "returnTo") {
      const ok = safeReturnTo(v);
      if (ok) qs.set("returnTo", ok);
      return;
    }
    if (v != null && v !== "") qs.set(k, String(v));
  });
  const q = qs.toString();
  return `/metrics/${encodeURIComponent(metricId)}${q ? `?${q}` : ""}`;
}

export function relatedMetricHref(metricId, scope = {}) {
  return metricHref(metricId, {
    fy: scope.fy || DEFAULT_FY,
    division: scope.division,
    district: scope.district,
    sro: scope.sro,
    slices: {
      article: scope.article,
      urbanRural: scope.urbanRural,
      ...(scope.extras || {}),
    },
  }, {
    compare_to: scope.compare_to,
    dimension: scope.dimension,
    period: scope.period,
    returnTo: scope.returnTo,
  });
}

export function grainCrumbs({ metricId, family, scope = {}, returnTo } = {}) {
  const home = safeReturnTo(returnTo || scope.returnTo) || "/";
  const extras = { ...(scope.extras || {}) };
  delete extras.returnTo;
  const base = {
    fy: scope.fy,
    article: scope.article,
    urbanRural: scope.urbanRural,
    extras,
    returnTo: returnTo || scope.returnTo,
  };
  const crumbs = [
    { key: "home", testid: "metric-crumb-home", label: "Command Centre", to: home },
  ];
  if (family === "SYS") {
    crumbs.push({
      key: "state",
      testid: "metric-crumb-state",
      label: "Maharashtra (shared)",
      to: relatedMetricHref(metricId, { ...base }),
      current: true,
    });
    return crumbs;
  }
  crumbs.push({
    key: "state",
    testid: "metric-crumb-state",
    label: "Maharashtra",
    to: relatedMetricHref(metricId, { ...base }),
    current: !scope.division && !scope.district && !scope.sro,
  });
  if (scope.division) {
    crumbs.push({
      key: "division",
      testid: "metric-crumb-division",
      label: scope.division,
      to: relatedMetricHref(metricId, { ...base, division: scope.division }),
      current: !scope.district && !scope.sro,
    });
  }
  if (scope.district) {
    crumbs.push({
      key: "district",
      testid: "metric-crumb-district",
      label: scope.district,
      to: relatedMetricHref(metricId, { ...base, division: scope.division, district: scope.district }),
      current: !scope.sro,
    });
  }
  if (scope.sro) {
    crumbs.push({
      key: "sro",
      testid: "metric-crumb-sro",
      label: scope.sro,
      to: relatedMetricHref(metricId, {
        ...base, division: scope.division, district: scope.district, sro: scope.sro,
      }),
      current: true,
    });
  }
  return crumbs;
}

export function useMetricHref() {
  const drill = useDrillOptional() || {};
  const auth = useAuth();
  const loc = useLocation();
  const preview = hqPreviewGrain(auth);
  const drillActive = drill.geoLevel && drill.geoLevel !== "state";
  const grain = {
    fy: drill.fy,
    division: drill.division || (!drillActive ? preview.division : undefined),
    district: drill.district || (!drillActive ? preview.district : undefined),
    sro: drill.sro || (!drillActive ? preview.sro : undefined),
    slices: drill.slices || {},
  };
  const here = `${loc.pathname || ""}${loc.search || ""}`;
  return (metricId, extra = {}) => {
    const fromMetric = (loc.pathname || "").startsWith("/metrics");
    const returnTo = extra.returnTo || (fromMetric ? undefined : here);
    return metricHref(metricId, grain, { ...extra, returnTo });
  };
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
