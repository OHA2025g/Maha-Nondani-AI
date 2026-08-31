/** Derive Insights / Recommendations / Action items from existing module payloads. No invented KPI IDs. */

export function num(v) {
  if (v == null || v === "") return null;
  if (typeof v === "number" && Number.isFinite(v)) return v;
  if (typeof v === "object" && v !== null && "value" in v) return num(v.value);
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

function item(id, title, detail, extra = {}) {
  return { id, title, detail, ...extra };
}

/** Stamp catalog metric ids only — never free-text labels like "Revenue Gap". */
export function catalogMetricId(raw, fallback = null) {
  if (raw == null || raw === "") return fallback;
  const key = String(raw).trim();
  if (/^[A-Z]{2,5}-\d{2}$/.test(key)) return key;
  const aliases = {
    "Revenue Gap": "REV-08",
    Achievement: "REV-08",
    Pendency: "PEN-01",
    Forecast: "REV-10",
  };
  return aliases[key] || fallback;
}

function withMetric(it, metric, filter = null) {
  const mid = catalogMetricId(metric);
  if (!mid) return it;
  return { ...it, metric: mid, ...(filter || {}) };
}

function kpisOf(data) {
  return data?.kpis || {};
}

export function buildExecutivePack(data, grain = "scope") {
  const k = kpisOf(data);
  const ach = num(k.achievement);
  const pend = num(k.pendency);
  const sla = num(k.sla_compliance);
  const risk = num(k.risk_index);
  const gap = num(data?.run_rate?.gap_to_target_cr);
  const worst = (data?.league || []).slice().sort((a, b) => (a.achievement || 0) - (b.achievement || 0))[0];
  const loser = data?.movers?.losers?.[0];
  const prio = data?.priority_actions || [];
  const insights = [
    ach != null && withMetric(item("ex-ach", `Target achievement is ${ach}%`, `Grain: ${grain}. Catalog REV-08.`), "REV-08"),
    worst && withMetric(
      item("ex-worst", `${worst.name} is lowest on achievement`, `${worst.achievement}% of target · ${worst.division || "division"} grain.`),
      "REV-08",
      { district: worst.name, division: worst.division },
    ),
    gap != null && withMetric(item("ex-gap", `Run-rate gap to target is ${gap} Cr`, "From existing run_rate pack, not a new formula."), "REV-09"),
    pend != null && withMetric(item("ex-pen", `Open pendency is ${pend.toLocaleString()}`, "PEN-01 district pendency grain."), "PEN-01"),
  ].filter(Boolean);
  const recommendations = [
    ach != null && ach < 95 && withMetric(item("ex-r1", "Focus JDR reviews on districts below 95% achievement", "Keep REV-08; do not overlay MIS ₹ Cr."), "REV-08"),
    sla != null && sla < 90 && withMetric(item("ex-r2", "Raise SLA follow-up where compliance is under 90%", "SRV-03 offices in this grain."), "SRV-03"),
    risk != null && risk >= 50 && withMetric(item("ex-r3", "Treat composite risk as a review lead, not a finding", "RSK-03 · authorised officer review."), "RSK-03"),
    loser && withMetric(
      item("ex-r4", `Check YoY mover ${loser.name}`, `${loser.growth_yoy}% growth_yoy from the movers mart.`),
      "REV-08",
      { district: loser.name, division: loser.division },
    ),
  ].filter(Boolean);
  const actions = (prio.length ? prio.slice(0, 4) : [
    worst && {
      title: `Review revenue gap in ${worst.name}`,
      severity: (worst.achievement || 100) < 90 ? "Critical" : "High",
      district: worst.name,
      division: worst.division,
      metric: "REV-08",
      owner: `JDR ${worst.name}`,
    },
  ].filter(Boolean)).map((a, i) => ({
    id: a.id || `ex-a-${i}`,
    title: a.title,
    detail: [a.district, a.owner].filter(Boolean).join(" · "),
    severity: a.severity || "High",
    district: a.district,
    division: a.division,
    metric: catalogMetricId(a.metric, "REV-08"),
    owner: a.owner,
    module: "executive",
  }));
  return { insights, recommendations, actions };
}

export function buildForecastPack(data) {
  const k = kpisOf(data);
  const ytd = num(k.revenue_ytd);
  const fc = num(k.fy_forecast);
  const gap = num(k.expected_gap);
  const prob = num(k.target_probability);
  const weak = (data?.district_forecast || []).slice().sort((a, b) => (a.target_prob || 0) - (b.target_prob || 0))[0];
  const alert = (data?.alerts || [])[0];
  const insights = [
    ytd != null && fc != null && item("fc-i1", `YTD ${ytd} Cr vs FY forecast ${fc} Cr`, "Forecast overview kpis.revenue_ytd / fy_forecast."),
    gap != null && item("fc-i2", `Expected gap vs target is ${gap} Cr`, "kpis.expected_gap from the same overview."),
    prob != null && item("fc-i3", `Target probability is ${prob}% (${k.risk_level || "n/a"})`, "kpis.target_probability."),
  ].filter(Boolean);
  const recommendations = [
    ...(data?.alerts || []).slice(0, 3).map((a, i) => item(`fc-r-${i}`, a.recommendation, `${a.title} · lead ${a.lead_days}d`)),
    weak && item("fc-r-w", `Prioritise ${weak.district} in the hierarchy view`, `Target probability ${weak.target_prob}%.`),
  ].filter(Boolean);
  const actions = [
    alert && {
      id: "fc-a1",
      title: alert.title,
      detail: alert.recommendation,
      severity: alert.severity || "High",
      module: "forecast",
      metric: "REV-10",
    },
    weak && {
      id: "fc-a2",
      title: `District forecast review: ${weak.district}`,
      detail: `Prob ${weak.target_prob}% · forecast ${weak.forecast_cr} Cr`,
      severity: (weak.target_prob || 100) < 40 ? "High" : "Medium",
      district: weak.district,
      division: weak.division,
      module: "forecast",
      metric: "REV-08",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildRiskPack(data, cases) {
  const k = kpisOf(data);
  const high = num(k.high_risk_cases);
  const conf = num(k.confirmed_cases);
  const exp = num(k.reviewable_exposure_cr);
  const fp = num(k.false_positive_rate);
  const topReason = (data?.pareto || [])[0];
  const hot = (data?.heat || []).slice().sort((a, b) => (b.risk_index || 0) - (a.risk_index || 0))[0];
  const queue = Array.isArray(cases) ? cases.length : num(k.high_risk_cases);
  const insights = [
    high != null && item("rk-i1", `${high} high-risk cases (score ≥ 80)`, "From scoped risk_cases, RSK-04 grain."),
    exp != null && item("rk-i2", `Reviewable exposure ${exp} Cr`, "Sum of case exposure_lakh / 100."),
    conf != null && item("rk-i3", `${conf} confirmed leakage cases`, "status = Confirmed in the case mart."),
  ].filter(Boolean);
  const recommendations = [
    topReason && item("rk-r1", `Investigate primary reason: ${topReason.reason}`, `${topReason.count} cases in the Pareto.`),
    fp != null && fp > 12 && item("rk-r2", "Keep false-positive monitoring on the review queue", `FPR ${fp}% · RSK-08.`),
    hot && item("rk-r3", `Heat is highest in ${hot.name}`, `risk_index ${hot.risk_index} · ${hot.cases || 0} cases.`),
  ].filter(Boolean);
  const topCase = Array.isArray(cases) ? cases[0] : null;
  const actions = [
    {
      id: "rk-a1",
      title: "Clear the officer review queue",
      detail: `${queue || 0} cases in scope`,
      severity: "High",
      module: "risk",
      metric: "RSK-04",
      district: topCase?.district,
    },
    hot && {
      id: "rk-a2",
      title: `District risk review: ${hot.name}`,
      detail: `risk_index ${hot.risk_index}`,
      severity: (hot.risk_index || 0) >= 70 ? "Critical" : "High",
      district: hot.name,
      division: hot.division,
      module: "risk",
      metric: "RSK-03",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildFraudPack(data) {
  const k = kpisOf(data);
  const leads = num(k.active_leads);
  const crit = num(k.critical);
  const cross = num(k.cross_district);
  const exp = num(k.exposure_cr);
  const top = (data?.top_networks || [])[0];
  const driver = (data?.drivers || [])[0];
  const insights = [
    leads != null && item("fd-i1", `${leads} active network leads in scope`, "fraud_networks after RBAC filter."),
    crit != null && item("fd-i2", `${crit} marked Critical`, "severity field on the network mart."),
    cross != null && item("fd-i3", `${cross} cross-district networks`, "NW-05 grain · do not rename."),
  ].filter(Boolean);
  const recommendations = [
    driver && item("fd-r1", `Weight reviews toward ${driver.name}`, `${driver.value} on the driver composition chart.`),
    exp != null && item("fd-r2", `Potential exposure ${exp} Cr is a lead, not a demand`, "NW-07."),
    top && item("fd-r3", `Open network ${top.network_id || top.id || top.name}`, `risk_score ${top.risk_score}.`),
  ].filter(Boolean);
  const actions = [
    top && {
      id: "fd-a1",
      title: `Review network ${top.network_id || top.id || top.name}`,
      detail: `score ${top.risk_score} · ${top.district || "scoped"}`,
      severity: top.severity || "High",
      district: top.district,
      module: "fraud",
      metric: "NW-02",
    },
    crit != null && crit > 0 && {
      id: "fd-a2",
      title: "Assign critical networks to investigation",
      detail: `${crit} critical in this grain`,
      severity: "Critical",
      module: "fraud",
      metric: "NW-02",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildOfficePack(data) {
  const k = kpisOf(data);
  const wait = num(k.avg_wait_min);
  const util = num(k.capacity_utilisation);
  const over = num(k.overloaded_offices);
  const backlog = num(k.backlog);
  const rec = (data?.recommendations || data?.overloaded || [])[0];
  const insights = [
    wait != null && item("of-i1", `Average wait (P50) is ${wait} min`, "Mean of sros.wait_p50 in scope · SRV-04."),
    util != null && item("of-i2", `Capacity utilisation ${util}%`, "demand vs capacity · CAP-02."),
    over != null && item("of-i3", `${over} offices above 100% utilisation`, "Filtered sros.utilisation > 100."),
  ].filter(Boolean);
  const recommendations = [
    ...(data?.recommendations || []).slice(0, 3).map((r, i) => item(`of-r-${i}`, `${r.action} at ${r.sro}`, `Expected wait drop ${r.expected_wait_drop_pct}% · needs human approval.`)),
    backlog != null && backlog > 0 && item("of-r-b", `Work the ${backlog.toLocaleString()} backlog items`, "Sum of sros.backlog — not a new PEN formula."),
  ].filter(Boolean);
  const topOver = (data?.overloaded || [])[0];
  const actions = [
    topOver && {
      id: "of-a1",
      title: `Capacity action: ${topOver.code || topOver.name}`,
      detail: `Util ${topOver.utilisation}% · wait P50 ${topOver.wait_p50}m`,
      severity: "High",
      district: topOver.district,
      module: "office",
      metric: "CAP-06",
    },
    rec && rec.sro && {
      id: "of-a2",
      title: rec.action || "Staffing recommendation",
      detail: rec.sro,
      severity: "Medium",
      module: "office",
      metric: "CAP-01",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildRefundPack(data, cases) {
  const k = kpisOf(data);
  const pending = num(k.pending_cases);
  const amt = num(k.pending_amount_cr);
  const over90 = num(k.over_90_days);
  const breach = num(k.breach_rate);
  const unpaid = num(k.approved_unpaid_cr);
  const hot = (data?.pendency_map || []).slice().sort((a, b) => (b.pending || 0) - (a.pending || 0))[0];
  const insights = [
    pending != null && item("rf-i1", `${pending} pending refund/adjudication cases`, "status = Pending in refund_cases."),
    amt != null && item("rf-i2", `Pending amount ${amt} Cr`, "Sum amount_lakh / 100."),
    over90 != null && item("rf-i3", `${over90} cases older than 90 days`, "PEN-08 ageing grain."),
  ].filter(Boolean);
  const recommendations = [
    breach != null && breach > 10 && item("rf-r1", "Prioritise SLA-breached cases in the queue", `Breach rate ${breach}%.`),
    unpaid != null && unpaid > 0 && item("rf-r2", `Clear approved-unpaid of ${unpaid} Cr`, "Approved status still unpaid."),
    hot && item("rf-r3", `District concentration in ${hot.name}`, `${hot.pending} pending.`),
  ].filter(Boolean);
  const sample = Array.isArray(cases) ? cases.find((c) => c.status === "Pending") : null;
  const actions = [
    {
      id: "rf-a1",
      title: "Work aged refund cases (>90 days)",
      detail: `${over90 || 0} in scope`,
      severity: "High",
      module: "refund",
      metric: "PEN-08",
      district: sample?.district || hot?.name,
    },
    hot && {
      id: "rf-a2",
      title: `District refund sweep: ${hot.name}`,
      detail: `${hot.pending} pending`,
      severity: "Medium",
      district: hot.name,
      division: hot.division,
      module: "refund",
      metric: "PEN-07",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildCitizenPack(data) {
  const k = kpisOf(data);
  const complete = num(k.completion_rate);
  const abandon = num(k.abandonment_rate);
  const ftr = num(k.first_time_right);
  const csat = num(k.csat);
  const hotspot = (data?.hotspots || [])[0];
  const friction = (data?.frictions || []).slice().sort((a, b) => (b.value || 0) - (a.value || 0))[0];
  const insights = [
    complete != null && item("cz-i1", `End-to-end completion ${complete}%`, "Last funnel step / first step."),
    abandon != null && item("cz-i2", `Abandonment ${abandon}%`, "CIT-05 overlay on the same funnel."),
    csat != null && item("cz-i3", `CSAT ${csat} / 5`, "citizen_journey csat field."),
  ].filter(Boolean);
  const recommendations = [
    friction && item("cz-r1", `Reduce friction at ${friction.stage || friction.row}: ${friction.issue || friction.col}`, `Intensity ${friction.value}.`),
    ftr != null && ftr < 85 && item("cz-r2", "Improve first-time-right with scrutiny checklists", `FTR ${ftr}%.`),
    hotspot && item("cz-r3", `Complaint hotspot: ${hotspot.district}`, `${hotspot.complaints} complaints.`),
  ].filter(Boolean);
  const actions = [
    hotspot && {
      id: "cz-a1",
      title: `Citizen hotspot review: ${hotspot.district}`,
      detail: `${hotspot.complaints} complaints`,
      severity: "Medium",
      district: hotspot.district,
      module: "citizen",
      metric: "CIT-05",
    },
    friction && {
      id: "cz-a2",
      title: `Fix ${friction.stage || "journey"} / ${friction.issue || "friction"}`,
      detail: `value ${friction.value}`,
      severity: "High",
      module: "citizen",
      metric: "CIT-04",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildAsrPack(data, zones) {
  const k = kpisOf(data);
  const div = num(k.avg_divergence);
  const up = num(k.revise_up);
  const down = num(k.revise_down);
  const list = Array.isArray(zones) ? zones : [];
  const topUp = list.filter((z) => z.recommendation === "Revise Up").sort((a, b) => (b.divergence_pct || 0) - (a.divergence_pct || 0))[0];
  const insights = [
    div != null && item("as-i1", `Average market–ASR divergence ${div}%`, "Mean of zone.divergence_pct in scope."),
    up != null && item("as-i2", `${up} zones flagged Revise Up`, "Existing zone.recommendation, not a new ID."),
    down != null && item("as-i3", `${down} zones flagged Revise Down`, "Hold otherwise."),
  ].filter(Boolean);
  const recommendations = [
    topUp && item("as-r1", `Prioritise zone ${topUp.zone_code}`, `divergence ${topUp.divergence_pct}% in ${topUp.district}.`),
    up != null && up > 0 && item("as-r2", "Run revenue-neutral simulation before any ASR change", "Decision-support only."),
  ].filter(Boolean);
  const actions = [
    topUp && {
      id: "as-a1",
      title: `ASR review ${topUp.zone_code}`,
      detail: `${topUp.district} · ${topUp.recommendation}`,
      severity: "High",
      district: topUp.district,
      module: "asr",
      metric: "ZONE-02",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildWorkPack(data, sla) {
  const rows = Array.isArray(data) ? data : (data?.cases || []);
  const count = data?.count != null ? data.count : rows.length;
  const open = rows.filter((r) => ["Open", "Assigned", "Escalated"].includes(r.status)).length;
  const breached = (sla?.by_status || sla?.rows || []).find?.((r) => /breach/i.test(r.status || r.name)) 
    || rows.filter((r) => r.sla_status === "Breached" || r.sla === "Breached");
  const insights = [
    item("wk-i1", `${count} cases in your queue`, "GET /cases scoped to the signed-in officer."),
    item("wk-i2", `${open} still open / assigned / escalated`, "Status field on the case register."),
  ];
  const recommendations = [
    open > 0 && item("wk-r1", "Self-assign or advance the oldest open items first", "Maker-checker stays on the existing transitions."),
    Array.isArray(breached) && breached.length > 0 && item("wk-r2", "Clear SLA-breached work before new intake", `${breached.length} breached signals.`),
  ].filter(Boolean);
  const first = rows[0];
  const actions = [
    first && {
      id: "wk-a1",
      title: first.title || `Work case ${first.id}`,
      detail: `${first.status || ""} · ${first.district || ""}`.trim(),
      severity: first.severity || "Medium",
      district: first.district,
      module: first.module || "cases",
      metric: first.metric,
      skipCase: true,
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildLabsPack(data) {
  const recs = data?.gap?.recommendations || [];
  const insightsSrc = data?.cross?.insights || [];
  const insights = insightsSrc.length
    ? insightsSrc.slice(0, 4).map((ins, i) => item(`lb-i-${i}`, typeof ins === "string" ? ins : (ins.title || ins.text), ins.detail || "Labs sandbox."))
    : [item("lb-i0", "Capability Labs is a sandbox track", "Do not treat labs outputs as certified KPIs.")];
  const recommendations = recs.slice(0, 4).map((r, i) => item(`lb-r-${i}`, r.action || r.title || "Gap action", r.detail || r.module || "gap.recommendations"));
  const actions = recs.slice(0, 3).map((r, i) => ({
    id: `lb-a-${i}`,
    title: r.action || r.title || "Labs follow-up",
    detail: r.module || "sandbox",
    severity: "Low",
    module: "labs",
  }));
  return { insights, recommendations, actions };
}

export function buildProfilePack(profile, ux) {
  const insights = [
    item("pr-i1", `Signed in as ${profile?.email || "officer"}`, `Role ${profile?.role || ""} · tenant ${profile?.tenant_id || ""}`.trim()),
    item("pr-i2", profile?.mfa?.enrolled ? "MFA is enrolled" : "MFA is not enrolled", "From /admin/profile."),
  ];
  const recommendations = [
    !profile?.mfa?.enrolled && item("pr-r1", "Enroll sandbox TOTP MFA", "Security panel on this page."),
    (ux?.font_scale || 1) !== 1 && item("pr-r2", `Font scale is ${ux.font_scale}`, "UX preference from /pending/preferences/ux."),
  ].filter(Boolean);
  const actions = [
    !profile?.mfa?.enrolled && {
      id: "pr-a1",
      title: "Enroll MFA",
      detail: "Use the Security panel — no case create.",
      severity: "Medium",
      skipCase: true,
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildAdminPack({ flags, users, findings, ip }) {
  const flagOff = Object.entries(flags || {}).filter(([, v]) => !v).map(([k]) => k);
  const openFindings = (findings || []).filter((f) => f.status !== "Closed");
  const insights = [
    item("ad-i1", `${(users || []).length} users in the directory`, "GET /admin/users."),
    item("ad-i2", `${openFindings.length} open security findings`, "GET /admin/security/findings."),
    item("ad-i3", ip?.enabled ? "IP allowlist is enabled" : "IP allowlist is off", "GET /admin/ip-policy."),
  ];
  const recommendations = [
    openFindings[0] && item("ad-r1", `Address finding: ${openFindings[0].title || openFindings[0].id}`, openFindings[0].severity || ""),
    flagOff[0] && item("ad-r2", `Review disabled flag ${flagOff[0]}`, "Feature flags panel."),
  ].filter(Boolean);
  const actions = [
    openFindings[0] && {
      id: "ad-a1",
      title: `Triage ${openFindings[0].title || "security finding"}`,
      detail: openFindings[0].severity || "Medium",
      severity: openFindings[0].severity === "Critical" ? "Critical" : "High",
      module: "admin",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildAdminDataPack({ connectors, dq }) {
  const live = (connectors || []).filter((c) => c.status === "live").length;
  const cand = (connectors || []).filter((c) => c.status === "live-candidate").length;
  const scores = dq?.completeness && typeof dq.completeness === "object"
    ? Object.values(dq.completeness).map((v) => Number(v)).filter((n) => Number.isFinite(n))
    : [];
  const complete = scores.length
    ? Math.round(scores.reduce((s, n) => s + n, 0) / scores.length)
    : num(dq?.completeness);
  const insights = [
    item("dq-i1", `${live} connectors live · ${cand} live-candidates`, "ingest/connectors. Sync does not mark live."),
    complete != null && item("dq-i2", `Mean source completeness ${complete}%`, "Average of ingest/data-quality completeness map."),
  ].filter(Boolean);
  const stale = (connectors || []).find((c) => c.status !== "live");
  const recommendations = [
    stale && item("dq-r1", `Dual-run or promote ${stale.name || stale.id}`, stale.status),
    item("dq-r2", "Keep certify freeze separate from connector sync", "SYS / DQA catalog IDs unchanged."),
  ].filter(Boolean);
  const actions = [
    stale && {
      id: "dq-a1",
      title: `Follow up connector ${stale.name || stale.id}`,
      detail: stale.status,
      severity: "Medium",
      module: "admin",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildWorkspacePack(ws, extra = {}) {
  const tiles = ws?.tiles || extra.tiles || [];
  const certify = ws?.certify || {};
  const geo = extra.geo || ws?.extras?.geo_breakdown || extra.geo_breakdown || [];
  const worst = geo.slice().sort((a, b) => (a.achievement || 0) - (b.achievement || 0))[0];
  const drifted = tiles.filter((t) => t.meta && t.meta.certify_match === false);
  const insights = [
    item("ws-i1", `${tiles.length} catalog tiles in this workspace`, extra.label || ws?.workspace?.name || "Command Centre workspace"),
    certify.total != null && item("ws-i2", `Certify ${certify.matched || 0}/${certify.total} (${certify.status || "n/a"})`, "Same snapshot as certify/workspaces — no new IDs."),
    tiles[0] && item("ws-i3", `${tiles[0].meta?.label || tiles[0].id}: ${tiles[0].value ?? "—"}`, `Catalog ${tiles[0].id}.`),
  ].filter(Boolean);
  const recommendations = [
    drifted[0] && item("ws-r1", `Review drift on ${drifted[0].id}`, "Control expected vs snapshot; do not invent a substitute ID."),
    worst && item("ws-r2", `Lowest achievement in this grain: ${worst.name || worst.district}`, `${worst.achievement}% · keep REV-08.`),
  ].filter(Boolean);
  const actions = [
    drifted[0] && {
      id: "ws-a1",
      title: `Certify follow-up ${drifted[0].id}`,
      detail: drifted[0].meta?.label || drifted[0].id,
      severity: "High",
      module: "executive",
      metric: drifted[0].id,
    },
    worst && {
      id: "ws-a2",
      title: `Review ${worst.name || worst.district}`,
      detail: `achievement ${worst.achievement}%`,
      severity: (worst.achievement || 100) < 90 ? "High" : "Medium",
      district: worst.name || worst.district,
      division: worst.division,
      module: "executive",
      metric: "REV-08",
    },
  ].filter(Boolean);
  return { insights, recommendations, actions };
}

export function buildInsightPack(module, data, extra) {
  switch (module) {
    case "executive":
      return buildExecutivePack(data, extra?.grain || "statewide");
    case "forecast":
      return buildForecastPack(data);
    case "risk":
      return buildRiskPack(data, extra?.cases);
    case "fraud":
      return buildFraudPack(data);
    case "office":
      return buildOfficePack(data);
    case "refund":
      return buildRefundPack(data, extra?.cases);
    case "citizen":
      return buildCitizenPack(data);
    case "asr":
      return buildAsrPack(data, extra?.zones);
    case "work":
      return buildWorkPack(data, extra?.sla);
    case "labs":
      return buildLabsPack(data);
    case "profile":
      return buildProfilePack(data, extra?.ux);
    case "admin":
      return buildAdminPack(extra || data || {});
    case "admin-data":
      return buildAdminDataPack(extra || data || {});
    case "workspace":
      return buildWorkspacePack(data, extra);
    default: {
      const _exhaustive = module;
      return { insights: [item("unk", `No pack for ${_exhaustive}`, "")], recommendations: [], actions: [] };
    }
  }
}
