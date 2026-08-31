import React, { useEffect, useState } from "react";
import { Link, Navigate, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import api, { fmtCr, fmtNum, fmtPct, downloadExport } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useDrill } from "../lib/drillContext";
import { OVERVIEW_KPI_METRICS, ACTION_METRIC } from "../lib/drillLinks";
import { useMetricHref } from "../lib/metricLinks";
import { IGR_DISTRICTS, IGR_DISTRICT_DIVISION, IGR_DIVISION_DISTRICTS, defaultSroOffice, matchSroOffice, districtCommandPath } from "../lib/modules";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import MaharashtraMap from "../components/MaharashtraMap";
import { AlertTriangle, Download } from "lucide-react";
import TrendChart from "@/components/viz/TrendChart";

const TABS = [
  { id: "overview", label: "Office Overview" },
  { id: "operations", label: "Queue & wait" },
  { id: "actions", label: "My actions" },
];

export default function Sro() {
  const { user, previewDistrict, previewOffice, setPreviewDistrict, setPreviewOffice } = useAuth();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTab] = useState("overview");
  const [assigning, setAssigning] = useState(null);

  const isNativeSro = user?.role === "SRO";
  const isNativeJdr = user?.role === "JDR";
  const isNativeDig = user?.role === "DIG";
  const nativeDistrict = user?.district || user?.jurisdiction?.district || "Pune";
  const nativeDivision = user?.division || user?.jurisdiction?.division || IGR_DISTRICT_DIVISION[nativeDistrict] || "Pune";
  const nativeOffice = user?.office || user?.jurisdiction?.office || defaultSroOffice(nativeDistrict);
  const requestedDistrict = searchParams.get("district");
  const requestedOffice = searchParams.get("office");
  const divisionDistricts = IGR_DIVISION_DISTRICTS[nativeDivision] || [];
  const hqDistrict = (requestedDistrict && IGR_DISTRICT_DIVISION[requestedDistrict])
    ? requestedDistrict
    : (previewDistrict && IGR_DISTRICT_DIVISION[previewDistrict] ? previewDistrict : "Pune");
  const district = isNativeSro
    ? nativeDistrict
    : (isNativeJdr
      ? nativeDistrict
      : (isNativeDig
        ? ((requestedDistrict && divisionDistricts.includes(requestedDistrict)) ? requestedDistrict : (divisionDistricts[0] || "Pune"))
        : hqDistrict));
  const division = IGR_DISTRICT_DIVISION[district] || nativeDivision || "Pune";
  const officeName = isNativeSro ? nativeOffice : (requestedOffice || previewOffice || defaultSroOffice(district));

  useEffect(() => {
    if (isNativeSro && ((requestedDistrict && requestedDistrict !== nativeDistrict) || (requestedOffice && requestedOffice !== nativeOffice))) {
      setSearchParams({}, { replace: true });
    }
    if (isNativeJdr && requestedDistrict && requestedDistrict !== nativeDistrict) {
      setSearchParams(requestedOffice ? { district: nativeDistrict, office: requestedOffice } : { district: nativeDistrict }, { replace: true });
    }
    if (isNativeDig && requestedDistrict) {
      const allowed = IGR_DIVISION_DISTRICTS[nativeDivision] || [];
      if (!allowed.includes(requestedDistrict)) {
        const fallback = allowed[0];
        setSearchParams(fallback ? { district: fallback, office: defaultSroOffice(fallback) } : {}, { replace: true });
      }
    }
  }, [isNativeSro, isNativeJdr, isNativeDig, requestedDistrict, requestedOffice, nativeDistrict, nativeOffice, nativeDivision, setSearchParams]);

  const fy = drill.fy || "2025-26";
  const { data: overview, loading, error, refetch } = useFetch(`/executive/overview?fy=${encodeURIComponent(fy)}`);
  const { data: sroRows, loading: sroLoading } = useFetch("/office/sros");
  const mine = matchSroOffice(sroRows, officeName, district);
  const code = mine?.code;
  const { data: drillPack, loading: drillLoading } = useFetch(
    code ? `/executive/drill/sro/${encodeURIComponent(code)}?fy=${encodeURIComponent(fy)}` : "",
  );

  useEffect(() => {
    drill.setDrill({
      fy: fy,
      geoLevel: "sro",
      geoKey: code || officeName,
      division,
      district,
      sro: code,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code, officeName, division, district, fy]);

  if (user?.role && user.role !== "SRO" && user.role !== "JDR" && user.role !== "DIG" && user.role !== "IGR-HQ") {
    return <Navigate to="/" replace />;
  }

  if (loading || sroLoading || (code && drillLoading)) return <Loader />;
  if (error || !overview) return <LoadError error={error} onRetry={refetch} />;

  const data = drillPack
    ? { ...overview, kpis: drillPack.kpis, trend: drillPack.trend, run_rate: drillPack.run_rate }
    : overview;

  const k = data.kpis || {};
  const meta = (key) => (k[key] && typeof k[key] === "object" && k[key].meta ? k[key].meta : k._meta?.[key]);
  const kpiVal = (key, fallback) => {
    const v = k[key];
    if (v && typeof v === "object" && "value" in v) return v.value;
    return fallback ?? v;
  };

  const geo = (data.geo || []).filter((p) => p.name === district);
  const actions = (data.priority_actions || []).filter((a) => a.district === district);
  const officeLabel = mine?.name || officeName;
  const districtOffices = (Array.isArray(sroRows) ? sroRows : []).filter((s) => s.district === district);

  const hrefFor = (id) => toMetric(id, { fy, division, district, sro: code });

  const assignAction = async (a, i) => {
    setAssigning(i);
    try {
      const { data: created } = await api.post("/cases", {
        title: a.title,
        module: "executive",
        severity: a.severity,
        division: a.division || division,
        district: a.district || district,
        metric: a.metric,
        owner: a.owner,
      });
      if (created?.id && user?.email) {
        await api.post(`/cases/${created.id}/assign`, {
          assignee: user.email,
          note: "Assigned from SRO Command Centre",
        });
      }
    } finally {
      setAssigning(null);
    }
  };

  const kpiDefs = [
    { testid: "kpi-revenue", key: "net_revenue_cr", label: "Net Revenue (YTD)", value: fmtCr(kpiVal("net_revenue_cr")), sub: `of ${officeLabel} grain`, trend: 4.6, accent: CHART.gold },
    { testid: "kpi-achievement", key: "achievement", label: "Target Achievement", value: fmtPct(kpiVal("achievement")), sub: "of office / district target", trend: kpiVal("achievement") > 95 ? 2.1 : -3.2 },
    { testid: "kpi-registrations", key: "registrations", label: "Registrations", value: fmtNum(kpiVal("registrations")), sub: "at this office grain", trend: 6.2, accent: CHART.green },
    { testid: "kpi-online", key: "online_share", label: "Online Share", value: fmtPct(kpiVal("online_share")), sub: "digital journeys", trend: 3.4, accent: CHART.teal },
    { testid: "kpi-sla", key: "sla_compliance", label: "SLA Compliance", value: fmtPct(kpiVal("sla_compliance")), sub: "this office", trend: 1.1, accent: CHART.primary },
    { testid: "kpi-pendency", key: "pendency", label: "Pendency", value: fmtNum(kpiVal("pendency")), sub: "open items", trend: -5.4, accent: CHART.saffron },
    { testid: "kpi-risk", key: "risk_index", label: "Risk Index", value: kpiVal("risk_index"), sub: "office composite", trend: -2.2, accent: CHART.red },
    { testid: "kpi-availability", key: "availability", label: "System Availability", value: fmtPct(kpiVal("availability")), sub: "shared statewide (SYS-01)", trend: 0.2, accent: CHART.green },
  ];

  const runRate = data.run_rate;

  return (
    <div>
      <PageHeader
        testid="sro-header"
        title={`${officeLabel} Command Centre`}
        subtitle={`${isNativeSro ? "SRO view" : "Office grain"} · FY ${data.fy || fy}. District rollups are on the JDR Command Centre.`}
        actions={(
          <div className="flex items-center gap-2">
            {(user?.role === "IGR-HQ" || isNativeDig) && (
              <select
                className="btn-ghost text-xs px-2 py-1.5"
                value={district}
                data-testid="sro-district-picker"
                onChange={(e) => {
                  const d = e.target.value;
                  const office = defaultSroOffice(d);
                  setPreviewDistrict?.(d);
                  setPreviewOffice?.(office);
                  setSearchParams({ district: d, office });
                }}
              >
                {(isNativeDig ? divisionDistricts : IGR_DISTRICTS).map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            )}
            {(user?.role === "IGR-HQ" || isNativeDig || isNativeJdr) && (
              <select
                className="btn-ghost text-xs px-2 py-1.5"
                value={mine?.name || officeName}
                data-testid="sro-office-picker"
                onChange={(e) => {
                  const name = e.target.value;
                  setPreviewOffice?.(name);
                  setSearchParams({ district, office: name });
                }}
              >
                {(districtOffices.length ? districtOffices : [{ name: officeName }]).map((s) => (
                  <option key={s.name} value={s.name}>{s.name}</option>
                ))}
              </select>
            )}
            <select className="btn-ghost text-xs px-2 py-1.5" value={fy} onChange={(e) => drill.setFy(e.target.value)} data-testid="fy-select">
              <option>2025-26</option>
              <option>2024-25</option>
            </select>
            <button className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5" data-testid="export-brief"
              onClick={() => downloadExport(
                user?.role === "IGR-HQ"
                  ? `/export/executive.pdf?district=${encodeURIComponent(district)}&office=${encodeURIComponent(officeName)}`
                  : "/export/executive.pdf",
                "sro_brief.pdf",
              )}>
              <Download size={13} /> Brief
            </button>
          </div>
        )}
      />

      {!isNativeSro && (
        <div className="mb-4">
          <Link className="text-xs text-[var(--primary)]" to={districtCommandPath(district)} data-testid="cc-ladder-parent">
            ← {district} District Command Centre
          </Link>
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        {kpiDefs.map((c) => (
          <KpiCard
            key={c.testid}
            testid={c.testid}
            label={c.label}
            value={c.value}
            sub={c.sub}
            trend={c.trend}
            accent={c.accent}
            meta={meta(c.key)}
            selected={drill.metricId === OVERVIEW_KPI_METRICS[c.key]}
            href={hrefFor(OVERVIEW_KPI_METRICS[c.key])}
          />
        ))}
      </div>

      <InsightPack module="executive" data={data} grain={officeLabel} />

      {runRate && (
        <div className="panel p-4 mb-4 text-sm text-[var(--text-2)] flex flex-wrap gap-4" data-testid="run-rate">
          <span>Run-rate pace: <strong className="text-[var(--text)]">{fmtCr(runRate.monthly_pace_cr)}/mo</strong></span>
          <span>Projected FY: <strong className="text-[var(--text)]">{fmtCr(runRate.projected_fy_cr)}</strong></span>
          <span>Gap to target: <strong className="text-[var(--text)]">{fmtCr(runRate.gap_to_target_cr)}</strong></span>
        </div>
      )}

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="sro-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="sro-revenue-trend"
            title={`${officeLabel} revenue vs target`}
            subtitle="Scoped series · ₹ Crore"
            ariaLabel="Office revenue versus target"
            className="lg:col-span-2"
            rows={data.trend || []}
            xKey="period"
            height={300}
            kind="composed"
            series={[
              { key: "revenue", type: "area", name: "Revenue" },
              { key: "target", type: "line", name: "Target", dashed: true },
            ]}
          />
          <Panel testid="sro-snapshot" title="Office snapshot" subtitle={code ? `Code ${code}` : "Office grain"}>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between"><span>Utilisation</span><strong>{mine?.utilisation != null ? `${mine.utilisation}%` : "—"}</strong></div>
              <div className="flex justify-between"><span>Wait P50</span><strong>{mine?.wait_p50 != null ? `${mine.wait_p50}m` : "—"}</strong></div>
              <div className="flex justify-between"><span>Backlog</span><strong>{mine?.backlog ?? "—"}</strong></div>
              <div className="flex justify-between"><span>District</span><strong>{district}</strong></div>
            </div>
          </Panel>
          <Panel testid="sro-map" className="lg:col-span-3" title={district} subtitle="Map clipped to this district">
            <MaharashtraMap
              variant="choropleth"
              clipToPoints
              mapTitle={`${district} · OFFICE`}
              points={geo}
              valueKey="achievement"
              unit="%"
              active={district}
              onSelect={() => {}}
              scale={[[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
            />
          </Panel>
        </div>
      )}

      {tab === "operations" && (
        <Panel testid="sro-ops" title="Queue & wait" subtitle="CAP / SRV grain for this office · staffing tools stay on Office Performance">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-sm">
            {[
              { label: "Utilisation (CAP-02)", value: mine?.utilisation != null ? `${mine.utilisation}%` : "—" },
              { label: "Wait P50 (SRV-04)", value: mine?.wait_p50 != null ? `${mine.wait_p50}m` : "—" },
              { label: "Wait P90", value: mine?.wait_p90 != null ? `${mine.wait_p90}m` : "—" },
              { label: "Backlog", value: mine?.backlog ?? "—" },
              { label: "Completion", value: mine?.completion_rate != null ? `${mine.completion_rate}%` : "—" },
              { label: "First-time right", value: mine?.first_time_right != null ? `${mine.first_time_right}%` : "—" },
              { label: "Staff", value: mine?.staff ?? "—" },
              { label: "Code", value: code || "—" },
            ].map((row) => (
              <div key={row.label} className="panel p-3 flex justify-between">
                <span>{row.label}</span><strong>{row.value}</strong>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {tab === "actions" && (
        <div className="grid md:grid-cols-2 gap-4 fade-up" data-testid="sro-actions">
          {actions.map((a, i) => (
            <div key={i} className="panel p-5 flex items-start gap-4" data-testid={`action-${i}`}>
              <AlertTriangle size={18} className="text-[var(--saffron)] mt-1" />
              <div className="flex-1">
                <Badge status={a.severity} />
                <button
                  type="button"
                  className="block text-sm font-medium mt-2 text-left"
                  onClick={() => drill.setDrill({ metricId: ACTION_METRIC[a.metric] || "REV-08" })}
                >
                  {a.title}
                </button>
                <button className="btn-ghost px-3 py-1 text-[11px] mt-3" data-testid={`assign-${i}`}
                  disabled={assigning === i} onClick={() => assignAction(a, i)}>
                  {assigning === i ? "Assigning…" : "Take action"}
                </button>
              </div>
            </div>
          ))}
          {!actions.length && <div className="text-sm text-[var(--text-3)]">No priority actions for this district.</div>}
        </div>
      )}
    </div>
  );
}
