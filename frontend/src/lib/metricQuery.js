/** Metric page query helpers — URL sync, errors, registry-driven filters. */

export const DEFAULT_FY = "2025-26";

export const PROTOCOL_KEYS = [
  "fy", "period", "from", "to", "geoLevel", "geoKey",
  "division", "district", "sro", "dimension", "group_by",
  "compare_to", "compareFy", "article", "urbanRural",
  "limit", "offset", "returnTo",
];

export const EXCEPTIONS_PAGE_SIZE = 25;

export function parseExceptionsOffset(params) {
  const raw = params instanceof URLSearchParams ? params.get("offset") : String(params || "0");
  const n = parseInt(raw || "0", 10);
  return Number.isFinite(n) && n > 0 ? n : 0;
}

export function exceptionsPageState({ offset = 0, limit = EXCEPTIONS_PAGE_SIZE, pageCount = 0, total = null } = {}) {
  const off = Math.max(0, Number(offset) || 0);
  const lim = Math.max(1, Number(limit) || EXCEPTIONS_PAGE_SIZE);
  const n = Math.max(0, Number(pageCount) || 0);
  const known = total != null && Number.isFinite(Number(total));
  const tot = known ? Math.max(0, Number(total)) : null;
  return {
    canPrev: off > 0,
    canNext: tot != null ? off + n < tot : n >= lim,
    from: n === 0 ? 0 : off + 1,
    to: off + n,
    total: tot,
    prevOffset: Math.max(0, off - lim),
    nextOffset: off + lim,
    show: off > 0 || (tot != null ? tot > lim : n >= lim),
  };
}

export const FILTER_LABELS = {
  fy: "FY",
  year: "Year",
  quarter: "Quarter",
  month: "Month",
  division: "Division",
  district: "District",
  sro: "SRO",
  article: "Instrument",
  urbanRural: "Urban / rural",
  compare_to: "Compare to",
  channel: "Channel",
  propertyType: "Property type",
  landType: "Land / use",
  riskBand: "Risk band",
  riskReason: "Risk reason",
  reviewStatus: "Review status",
  journeyStage: "Journey stage",
  refundStage: "Refund stage",
  refundReason: "Refund reason",
  entityType: "Entity type",
  investigationStatus: "Investigation",
  network: "Network",
  entity: "Entity",
  system: "System",
  qualityDimension: "Quality field",
  officer: "Officer",
  slot: "Slot",
  serviceType: "Service type",
  gender: "Gender",
  ageGroup: "Age group",
  ageBucket: "Age bucket",
  defaceStatus: "Defacement",
  valueRange: "Value band",
  auditYear: "Audit year",
  inspectionTeam: "Inspection team",
  zone: "ASR zone",
};

export const STATIC_OPTIONS = {
  fy: ["2025-26", "2024-25"],
  year: ["2024", "2025", "2026"],
  quarter: ["1", "2", "3", "4"],
  month: ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar"],
  division: ["Konkan", "Pune", "Nashik", "Ch. Sambhajinagar", "Amravati", "Nagpur"],
  urbanRural: ["urban", "rural"],
  channel: ["Online", "Offline"],
  riskBand: ["Low", "Medium", "High"],
  riskReason: [
    "ASR-Market Divergence", "Below Peer P5", "Area Inconsistency",
    "Article Misclassification", "Excess Concession", "Post-Reg Correction",
    "Structured Split", "Related-Party Transfer",
  ],
  reviewStatus: ["Open", "Under Review", "Confirmed", "Cleared"],
  refundStage: ["Filed", "Scrutiny", "Approved", "Paid", "Rejected"],
  refundReason: ["Excess duty", "Cancellation", "Rectification"],
  journeyStage: ["Search", "Data Entry", "Payment", "Appointment", "Office Visit"],
  entityType: ["Party", "Property", "SRO", "Document"],
  investigationStatus: ["Lead", "Investigating", "Referred", "Closed"],
  system: ["iSARITA", "e-Challan", "IGR Portal", "ASR"],
  qualityDimension: ["party_name", "property_id", "article", "consideration"],
  serviceType: ["Sale", "Gift", "Lease", "Mortgage", "Certified Copy"],
  slot: ["10:00–13:00", "13:00–16:00", "16:00–18:00"],
  ageBucket: ["0–7", "8–30", "31–90", "90+"],
};

const DIM_OPTION_KEYS = {
  fy: "fys",
  month: "months",
  quarter: "quarters",
  district: "districts",
  sro: "sros",
  article: "document_types",
  propertyType: "property_types",
  landType: "land_types",
  officer: "officers",
  gender: "genders",
  ageGroup: "age_groups",
  ageBucket: "age_buckets",
  slot: "slots",
  serviceType: "service_types",
  urbanRural: "urban_rural",
  valueRange: "value_ranges",
  defaceStatus: "deface_statuses",
  inspectionTeam: "inspection_teams",
  auditYear: "audit_years",
  qualityDimension: "data_fields",
};

export const PILOT_METRICS = {
  "REV-06": {
    family: "REV",
    kind: "financial",
    mustFilters: ["fy", "month", "division", "district", "sro", "article", "landType", "channel", "urbanRural"],
  },
  "PEN-01": {
    family: "PEN",
    kind: "operational",
    mustFilters: ["fy", "division", "district", "sro", "ageBucket", "officer"],
  },
  "SRV-03": {
    family: "SRV",
    kind: "operational",
    mustFilters: ["fy", "division", "district", "sro", "slot", "officer", "serviceType"],
  },
  "CAP-02": {
    family: "CAP",
    kind: "operational",
    mustFilters: ["fy", "division", "district", "sro", "slot"],
  },
  "RSK-01": {
    family: "RSK",
    kind: "risk",
    mustFilters: ["fy", "division", "district", "sro", "riskBand", "riskReason", "article", "propertyType"],
  },
  "NW-01": {
    family: "NW",
    kind: "network",
    mustFilters: ["fy", "district", "network", "entityType", "investigationStatus"],
  },
};

export function formatApiError(error) {
  if (error == null) return "Unable to load.";
  if (typeof error === "string") return error;
  if (Array.isArray(error)) return error.map(formatApiError).filter(Boolean).join("; ") || "Unable to load.";
  if (typeof error === "object") {
    if (error.message) return error.message;
    if (error.detail) return formatApiError(error.detail);
  }
  return String(error);
}

export function resolveMetricRoute({ errorMeta, error, metric } = {}) {
  const kind = errorKind(errorMeta, error);
  if (kind === "unknown") return "unknown";
  if (kind === "unauthorized") return "unauthorized";
  if (metric?.deprecated_alias || metric?.alias_of) return "alias";
  if (metric?.id) return "canonical";
  return "pending";
}

export function withDefaultFy(searchParams) {
  const next = new URLSearchParams(searchParams instanceof URLSearchParams ? searchParams : String(searchParams || ""));
  if (!next.get("fy")) next.set("fy", DEFAULT_FY);
  return next;
}

export function errorKind(meta, error) {
  const code = meta?.code || (typeof error === "object" && error?.code);
  const status = meta?.status;
  if (code === "unknown_metric" || status === 404) return "unknown";
  if (code === "unauthorized" || code === "unauthorized_scope" || status === 403) return "unauthorized";
  if (code === "deprecated_metric" || status === 410) return "deprecated";
  if (code === "invalid_filter" || status === 400) return "invalid_filter";
  if (code === "data_unavailable" || status === 422) return "unavailable";
  if (error) return "error";
  return null;
}

export function metricIdFromHref(href) {
  const m = String(href || "").match(/\/metrics\/([^/?#]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

export function visibleFilterKeys(metric) {
  const pack = metric?.filters || {};
  const hidden = new Set(pack.hidden || ["geoLevel", "geoKey"]);
  const supported = pack.supported || metric?.dimensions || [];
  return supported.filter((k) => k && !hidden.has(k));
}

export function filterOptions(key, dimensions) {
  const dim = dimensions || {};
  if (key === "sro" && Array.isArray(dim.sro_options) && dim.sro_options.length) {
    return dim.sro_options;
  }
  const fromApi = dim[DIM_OPTION_KEYS[key]];
  if (Array.isArray(fromApi) && fromApi.length) return fromApi;
  return STATIC_OPTIONS[key] || [];
}

export function normalizeFilterPack(supportedOrPack) {
  if (!supportedOrPack) return { supported: [], hidden: ["geoLevel", "geoKey"] };
  if (Array.isArray(supportedOrPack)) {
    return { supported: supportedOrPack, hidden: ["geoLevel", "geoKey"] };
  }
  return {
    supported: supportedOrPack.supported || [],
    hidden: supportedOrPack.hidden || ["geoLevel", "geoKey"],
  };
}

export function stripHiddenFilterKeys(params, pack) {
  const next = new URLSearchParams(params instanceof URLSearchParams ? params : String(params || ""));
  const { supported, hidden } = normalizeFilterPack(pack);
  const hide = new Set(hidden);
  const allow = new Set(supported);
  const keepProtocol = new Set(["fy", "offset", "compare_to", "from", "to", "period", "dimension", "group_by", "q", "lang", "returnTo"]);
  [...next.keys()].forEach((k) => {
    if (keepProtocol.has(k)) return;
    if (hide.has(k)) next.delete(k);
    else if (allow.size && !allow.has(k) && !PROTOCOL_KEYS.includes(k)) next.delete(k);
  });
  hide.forEach((k) => next.delete(k));
  return next;
}

export function clearMetricFilters(params) {
  const src = params instanceof URLSearchParams ? params : new URLSearchParams(String(params || ""));
  const next = new URLSearchParams();
  next.set("fy", src.get("fy") || DEFAULT_FY);
  const ret = src.get("returnTo");
  if (ret) next.set("returnTo", ret);
  return next;
}

export function readMetricSearch(searchParams) {
  const get = (k) => (searchParams?.get ? searchParams.get(k) : searchParams?.[k]) || "";
  const fy = get("fy") || DEFAULT_FY;
  const district = get("district");
  const division = get("division");
  const sro = get("sro");
  let geoLevel = get("geoLevel") || "";
  if (!geoLevel) {
    if (sro) geoLevel = "sro";
    else if (district) geoLevel = "district";
    else if (division) geoLevel = "division";
    else geoLevel = "state";
  }
  let geoKey = get("geoKey");
  if (!geoKey) {
    if (geoLevel === "district") geoKey = district || "Maharashtra";
    else if (geoLevel === "division") geoKey = division || "Maharashtra";
    else if (geoLevel === "sro") geoKey = sro || "Maharashtra";
    else geoKey = "Maharashtra";
  }
  const scope = {
    fy,
    geoLevel,
    geoKey,
    division,
    district,
    sro,
    article: get("article"),
    urbanRural: get("urbanRural"),
    compare_to: get("compare_to") || get("compareFy"),
    returnTo: get("returnTo"),
  };
  const extras = {};
  Object.keys(FILTER_LABELS).forEach((k) => {
    if (scope[k] != null) return;
    const v = get(k);
    if (v) extras[k] = v;
  });
  return { ...scope, extras };
}

export function applyFilterPatch(params, key, value, supportedOrPack) {
  const pack = normalizeFilterPack(supportedOrPack);
  const next = new URLSearchParams(params instanceof URLSearchParams ? params : String(params || ""));
  if (value) next.set(key, value);
  else next.delete(key);

  if (key === "geoLevel" && (!value || value === "state")) {
    next.delete("division");
    next.delete("district");
    next.delete("sro");
  }
  if (key === "district" && !value) {
    next.delete("sro");
  }
  if (key === "division" && !value) {
    next.delete("district");
    next.delete("sro");
  }
  if (key !== "offset") next.delete("offset");
  if (!next.get("fy")) next.set("fy", DEFAULT_FY);
  return stripHiddenFilterKeys(next, pack);
}

export function applyFilterPatches(params, patches, supportedOrPack) {
  let next = params;
  (patches || []).forEach((p) => {
    if (!p || !p.key || p.value == null || p.value === "") return;
    next = applyFilterPatch(next, p.key, p.value, supportedOrPack);
  });
  return next;
}

export function safeReturnTo(value) {
  const s = String(value || "");
  if (!s.startsWith("/") || s.startsWith("//") || s.includes("://")) return "";
  return s;
}

export function normalizeAgeBucket(label) {
  const raw = String(label || "");
  if (raw === "31+" || raw === "31–90") return "31–90";
  return raw;
}

export function heatmapColKey(family, kind) {
  if (kind === "age" || family === "PEN") return "ageBucket";
  if (kind === "counter") return "code";
  if (kind === "slot") return "slot";
  if (family === "RSK") return "riskReason";
  if (family === "NW") return "severity";
  return "article";
}

export function breakdownClickPatch({ dimension, nextLevel, row } = {}) {
  const r = row || {};
  const dim = dimension || nextLevel;
  if (dim === "division") return { key: "division", value: r.division || r.name };
  if (dim === "district") return { key: "district", value: r.name };
  if (dim === "sro") return { key: "sro", value: r.code || r.sro };
  if (dim === "article") return { key: "article", value: r.article || r.name };
  if (dim === "slot") return { key: "slot", value: r.slot || r.name };
  if (dim === "ageBucket") return { key: "ageBucket", value: normalizeAgeBucket(r.ageBucket || r.bucket || r.name) };
  if (dim === "serviceType") return { key: "serviceType", value: r.serviceType || r.name };
  if (dim === "riskBand") return { key: "riskBand", value: r.name };
  if (dim === "riskReason") return { key: "riskReason", value: r.riskReason || r.reason || r.name };
  if (dim === "network") return { key: "network", value: r.name || r.id };
  if (dim === "entity") return { key: "entity", value: r.id || r.code || r.name };
  if (dim === "zone") return { key: "zone", value: r.name || r.id };
  if (dim === "journeyStage") return { key: "journeyStage", value: r.name };
  if (dim === "channel") return { key: "channel", value: r.name || r.channel };
  if (dim === "defaceStatus") return { key: "defaceStatus", value: r.name };
  if (dim === "system") return { key: "system", value: r.name || r.id };
  if (dim === "qualityDimension") return { key: "qualityDimension", value: r.name || r.driver || r.field };
  if (dim === "officer") return { key: "officer", value: r.officer || r.name || r.driver };
  if (dim === "comparable") return null;
  if (dim === "transaction") {
    return r.article || r.name ? { key: "article", value: r.article || r.name } : { key: "dimension", value: "transaction" };
  }
  if ((nextLevel === "case" || dim === "case") && (r.reason || r.riskReason)) {
    return { key: "riskReason", value: r.reason || r.riskReason };
  }
  return null;
}

const AGE_BUCKET_SET = new Set(["0–7", "8–30", "31–90", "90+", "31+"]);

export function heatmapCellPatches(family, cell = {}, heatmapCol = "article") {
  const district = cell.district || cell.row;
  const patches = [];
  if (family === "CIT") {
    if (district) patches.push({ key: "journeyStage", value: district });
    return patches;
  }
  if (family === "DQA") {
    if (district) patches.push({ key: "district", value: district });
    const field = cell.qualityDimension || cell.article || cell.col;
    if (field && field !== "Missing fields") patches.push({ key: "qualityDimension", value: field });
    return patches;
  }
  if (district) patches.push({ key: "district", value: district });
  if (family === "RSK") {
    const col = cell.riskReason || cell.col || cell.article;
    if (col) patches.push({ key: "riskReason", value: col });
    return patches;
  }
  if (family === "PEN") {
    const col = cell.ageBucket || cell.col || cell.article;
    if (col) patches.push({ key: "ageBucket", value: normalizeAgeBucket(col) });
    return patches;
  }
  if (family === "NW") return patches;
  const article = cell.article || (heatmapCol === "article" ? cell.col : null);
  if (article) patches.push({ key: "article", value: article });
  return patches;
}

export function histogramBucketPatch(kind, bucket, family) {
  const b = String(bucket || "");
  if (!b || b === "Other") return null;
  if (kind === "age_buckets" || (family === "PEN" && AGE_BUCKET_SET.has(normalizeAgeBucket(b)))) {
    return { key: "ageBucket", value: normalizeAgeBucket(b) };
  }
  if ((kind === "histogram" || kind === "score") && (family === "RSK" || family === "NW")) {
    const lo = parseInt(b.split("-")[0], 10);
    if (!Number.isFinite(lo)) return null;
    return { key: "riskBand", value: lo >= 80 ? "High" : lo >= 50 ? "Medium" : "Low" };
  }
  return null;
}

export function mixSlicePatch(kind, row) {
  const r = row?.payload || row || {};
  const name = r.article || r.driver || r.name;
  if (!name || name === "Other") return null;
  if (kind === "property") return { key: "propertyType", value: name };
  if (kind === "urbanRural") return { key: "urbanRural", value: name === "Urban" ? "urban" : name === "Rural" ? "rural" : name };
  return { key: "article", value: name };
}

export function scatterZoneCode(point) {
  const p = point?.payload || point || {};
  return p.zone || p.zone_code || "";
}

export function journeyStageFromSankey(node) {
  const n = node?.payload || node || {};
  return n.stage || n.from || n.name || n.to || "";
}

export function metricQueryString(scope, extras = {}) {
  const q = new URLSearchParams();
  const fy = scope.fy || DEFAULT_FY;
  q.set("fy", fy);
  if (scope.geoLevel && scope.geoLevel !== "state") q.set("geoLevel", scope.geoLevel);
  if (scope.geoKey && scope.geoKey !== "Maharashtra") q.set("geoKey", scope.geoKey);
  ["division", "district", "sro", "article", "urbanRural", "compare_to"].forEach((k) => {
    if (scope[k]) q.set(k, scope[k]);
  });
  Object.entries(extras || {}).forEach(([k, v]) => {
    if (v != null && v !== "") q.set(k, String(v));
  });
  return q.toString();
}

export function panelForVisualType(visualType) {
  switch (visualType) {
    case "area":
    case "line":
      return "trend";
    case "choropleth":
      return "geography";
    case "table":
    case "bar":
      return "breakdown";
    case "histogram":
      return "distribution";
    case "pareto":
    case "ranked_bar":
    case "diverging_bar":
    case "scatter":
      return "drivers";
    case "sparkline":
      return "sparkline";
    case "waterfall":
      return "waterfall";
    case "stacked":
    case "treemap":
    case "donut":
      return "mix";
    case "heatmap":
    case "matrix_heatmap":
      return "heatmap";
    case "funnel":
      return "funnel";
    case "sankey":
      return "funnel";
    case "boxplot":
    case "range_bar":
    case "bullet":
      return "boxplot";
    case "network":
    case "node_link":
      return "network";
    case "timeline":
      return "timeline";
    case "kpi":
      return "hero";
    default:
      return null;
  }
}

/** Deep-dives only from registered visual_type → panel maps (no invented charts). */
export function panelEnabled(metric, name) {
  const mods = metric?.page_modules || [];
  if (mods.includes(name)) return true;
  return (metric?.visuals || []).some((v) => {
    if (!v?.visual_type || panelForVisualType(v.visual_type) == null) return false;
    return panelForVisualType(v.visual_type) === name;
  });
}

export function panelViewState({ loading, error, empty, unauthorized, insufficient } = {}) {
  if (unauthorized) return "unauthorized";
  if (error) return "error";
  if (loading) return "loading";
  if (insufficient) return "insufficient";
  if (empty) return "empty";
  return "ready";
}

export function trendVisualType(metric) {
  const types = (metric?.visuals || []).map((v) => v.visual_type);
  if (types.includes("line")) return "line";
  if (types.includes("area")) return "area";
  return "area";
}

export function applicableHeroFields(summary, unit) {
  const s = summary || {};
  const fields = [
    { key: "current", label: "Current", value: s.formatted || (s.current_value ?? s.value), testid: "metric-current", always: true },
    { key: "target", label: "Target", value: s.target, unit: unit === "%" ? "%" : unit, testid: "metric-target" },
    { key: "variance", label: "Variance", value: s.variance, unit, testid: "metric-variance" },
    { key: "achievement", label: "Achievement", value: s.achievement, unit: "%", testid: "metric-achievement" },
    { key: "prior", label: "Prior period", value: s.prior_period, unit, testid: "metric-prior" },
    { key: "yoy", label: "YoY", value: s.yoy, unit: "%", testid: "metric-yoy" },
    { key: "forecast", label: "Forecast", value: s.forecast, unit, testid: "metric-forecast" },
  ];
  return fields.filter((f) => f.always || (f.value != null && f.value !== ""));
}
