import React, { useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import api, { fmtCr, fmtNum, fmtPct, downloadExport } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useDrill } from "../lib/drillContext";
import { OVERVIEW_KPI_METRICS, resolveActionMetric } from "../lib/drillLinks";
import { useMetricHref } from "../lib/metricLinks";
import { IGR_DISTRICTS, IGR_DISTRICT_DIVISION, IGR_DIVISION_DISTRICTS, sroCommandPath } from "../lib/modules";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import MaharashtraMap from "../components/MaharashtraMap";
import { AlertTriangle, Download } from "lucide-react";
import RankedBar from "@/components/viz/RankedBar";
import TrendChart from "@/components/viz/TrendChart";

const TABS = [
  { id: "overview", label: "District Overview" },
  { id: "sros", label: "SRO command" },
  { id: "actions", label: "SRO actions" },
];

export default function District() {
  const { user, previewDistrict, setPreviewDistrict } = useAuth();
  const nav = useNavigate();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTab] = useState("overview");
  const [assigning, setAssigning] = useState(null);

  const nativeDistrict = user?.district || user?.jurisdiction?.district || "Pune";
  const nativeDivision = user?.division || user?.jurisdiction?.division || IGR_DISTRICT_DIVISION[nativeDistrict] || "Pune";
  const requested = searchParams.get("district");
  const isNativeJdr = user?.role === "JDR";
  const isNativeDig = user?.role === "DIG";
  const divisionDistricts = IGR_DIVISION_DISTRICTS[nativeDivision] || [];
  const hqDistrict = (requested && IGR_DISTRICT_DIVISION[requested])
    ? requested
    : (previewDistrict && IGR_DISTRICT_DIVISION[previewDistrict] ? previewDistrict : "Pune");
  const district = isNativeJdr
    ? nativeDistrict
    : (isNativeDig
      ? ((requested && divisionDistricts.includes(requested)) ? requested : (divisionDistricts[0] || "Pune"))
      : hqDistrict);
  const division = IGR_DISTRICT_DIVISION[district] || nativeDivision || "Pune";

  useEffect(() => {
    if (isNativeJdr && requested && requested !== nativeDistrict) {
      setSearchParams({}, { replace: true });
    }
    if (isNativeDig && requested) {
      const allowed = IGR_DIVISION_DISTRICTS[nativeDivision] || [];
      if (!allowed.includes(requested)) {
        const fallback = allowed[0];
        setSearchParams(fallback ? { district: fallback } : {}, { replace: true });
      }
    }
  }, [isNativeJdr, isNativeDig, requested, nativeDistrict, nativeDivision, setSearchParams]);

  useEffect(() => {
    drill.setDrill({
      fy: drill.fy || "2025-26",
      geoLevel: "district",
      geoKey: district,
      division,
      district,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [district, division]);

  const fy = drill.fy || "2025-26";
  const { data: overview, loading, error, refetch } = useFetch(`/executive/overview?fy=${encodeURIComponent(fy)}`);
  const { data: drillPack, loading: drillLoading } = useFetch(
    `/executive/drill/district/${encodeURIComponent(district)}?fy=${encodeURIComponent(fy)}`,
  );
  const { data: sroRows } = useFetch("/office/sros");

  if (user?.role === "SRO") {
    return <Navigate to="/sro" replace />;
  }
  if (user?.role && user.role !== "JDR" && user.role !== "DIG" && user.role !== "IGR-HQ") {
    return <Navigate to="/" replace />;
  }

  if (loading || drillLoading) return <Loader />;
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
  const sros = (Array.isArray(sroRows) ? sroRows : []).filter((s) => s.district === district);

  const hrefFor = (id, extra = {}) => toMetric(id, { fy, division, district, ...extra });

  const selectSro = (row) => {
    const code = row?.code || row;
    const office = row?.name || row?.code || row;
    drill.setDrill({ geoLevel: "sro", geoKey: code, division, district, sro: code });
    nav(sroCommandPath(district, office));
  };

  const assignAction = async (a, i) => {
    setAssigning(i);
    try {
      const { data: created } = await api.post("/cases", {
        title: a.title,
        module: "executive",
        severity: a.severity,
        division: a.division || division,
        district: a.district || district,
        metric: resolveActionMetric(a.metric),
        owner: a.owner,
      });
      if (created?.id && user?.email) {
        await api.post(`/cases/${created.id}/assign`, {
          assignee: user.email,
          note: "Assigned from District Command Centre",
        });
      }
    } finally {
      setAssigning(null);
    }
  };

  const kpiDefs = [
    { testid: "kpi-revenue", key: "net_revenue_cr", label: "Net Revenue (YTD)", value: fmtCr(kpiVal("net_revenue_cr")), sub: `of ${district} target ${fmtCr(kpiVal("target_cr", k.target_cr))}`, trend: 4.6, accent: CHART.gold },
    { testid: "kpi-achievement", key: "achievement", label: "Target Achievement", value: fmtPct(kpiVal("achievement")), sub: "of district annual target", trend: kpiVal("achievement") > 95 ? 2.1 : -3.2 },
    { testid: "kpi-registrations", key: "registrations", label: "Registrations", value: fmtNum(kpiVal("registrations")), sub: "in this district", trend: 6.2, accent: CHART.green },
    { testid: "kpi-online", key: "online_share", label: "Online Share", value: fmtPct(kpiVal("online_share")), sub: "digital journeys", trend: 3.4, accent: CHART.teal },
    { testid: "kpi-sla", key: "sla_compliance", label: "SLA Compliance", value: fmtPct(kpiVal("sla_compliance")), sub: "offices in district", trend: 1.1, accent: CHART.primary },
    { testid: "kpi-pendency", key: "pendency", label: "Pendency", value: fmtNum(kpiVal("pendency")), sub: "open items in district", trend: -5.4, accent: CHART.saffron },
    { testid: "kpi-risk", key: "risk_index", label: "Risk Index", value: kpiVal("risk_index"), sub: "district composite", trend: -2.2, accent: CHART.red },
    { testid: "kpi-availability", key: "availability", label: "System Availability", value: fmtPct(kpiVal("availability")), sub: "shared statewide (SYS-01)", trend: 0.2, accent: CHART.green },
  ];

  const runRate = data.run_rate;

  return (
    <div>
      <PageHeader
        testid="district-header"
        title={`${district} District Command Centre`}
        subtitle={`${isNativeDig ? "DIG drill" : "JDR view"} · FY ${data.fy || fy} · SRO grain. Division rollups are on the DIG Command Centre.`}
        actions={(
          <div className="flex items-center gap-2">
            {(user?.role === "IGR-HQ" || isNativeDig) && (
              <select
                className="btn-ghost text-xs px-2 py-1.5"
                value={district}
                data-testid="district-picker"
                onChange={(e) => {
                  const d = e.target.value;
                  setPreviewDistrict?.(d);
                  setSearchParams({ district: d });
                }}
              >
                {(isNativeDig ? divisionDistricts : IGR_DISTRICTS).map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            )}
            <select className="btn-ghost text-xs px-2 py-1.5" value={fy} onChange={(e) => drill.setFy(e.target.value)} data-testid="fy-select">
              <option>2025-26</option>
              <option>2024-25</option>
            </select>
            <button className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5" data-testid="export-brief"
              onClick={() => downloadExport(
                user?.role === "IGR-HQ" ? `/export/executive.pdf?district=${encodeURIComponent(district)}` : "/export/executive.pdf",
                "district_brief.pdf",
              )}>
              <Download size={13} /> Brief
            </button>
          </div>
        )}
      />

      {(isNativeDig || user?.role === "IGR-HQ") && (
        <div className="mb-4">
          <Link className="text-xs text-[var(--primary)]" to={isNativeDig ? "/division" : `/division?division=${encodeURIComponent(division)}`} data-testid="cc-ladder-parent">
            ← {division} Division Command Centre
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

      <InsightPack module="executive" data={data} grain={district} />

      {runRate && (
        <div className="panel p-4 mb-4 text-sm text-[var(--text-2)] flex flex-wrap gap-4" data-testid="run-rate">
          <span>Run-rate pace: <strong className="text-[var(--text)]">{fmtCr(runRate.monthly_pace_cr)}/mo</strong></span>
          <span>Projected FY: <strong className="text-[var(--text)]">{fmtCr(runRate.projected_fy_cr)}</strong></span>
          <span>Gap to target: <strong className="text-[var(--text)]">{fmtCr(runRate.gap_to_target_cr)}</strong></span>
        </div>
      )}

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="district-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="district-revenue-trend"
            title={`${district} revenue vs target`}
            subtitle="Scoped series · ₹ Crore"
            ariaLabel="District revenue versus target"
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
          <RankedBar
            testid="district-sro-league"
            title="SRO utilisation"
            subtitle="Click an office · CAP-02 grain"
            ariaLabel="SRO utilisation in district"
            rows={sros.map((r) => ({ name: r.code || r.name, value: r.utilisation, code: r.code, district: r.district, office: r.name }))}
            onSelect={(r) => r && selectSro({ code: r.code || r.name, name: r.office || r.name, district })}
          />
          <Panel testid="district-map" className="lg:col-span-3" title={`${district}`} subtitle="Map clipped to this district">
            <MaharashtraMap
              variant="choropleth"
              clipToPoints
              mapTitle={`${district} · DISTRICT`}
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

      {tab === "sros" && (
        <Panel testid="district-sro-table" title="SRO command" subtitle="Filter value is office code">
          <DataTable
            rowKey="code"
            onRow={(r) => selectSro(r)}
            rows={[...sros].sort((a, b) => (b.utilisation || 0) - (a.utilisation || 0))}
            columns={[
              { key: "code", label: "Code" },
              { key: "name", label: "Office" },
              { key: "utilisation", label: "Util %", render: (r) => `${r.utilisation ?? "—"}` },
              { key: "wait_p50", label: "Wait P50", render: (r) => r.wait_p50 != null ? `${r.wait_p50}m` : "—" },
              { key: "backlog", label: "Backlog" },
              {
                key: "open_metric",
                label: "Metric",
                render: (r) => (
                  <Link
                    className="btn-ghost text-[11px] px-2 py-0.5"
                    to={hrefFor("CAP-02", { sro: r.code })}
                    data-testid={`jdr-sro-metric-${r.code}`}
                    onClick={(e) => e.stopPropagation()}
                  >
                    Open CAP-02
                  </Link>
                ),
              },
            ]}
          />
        </Panel>
      )}

      {tab === "actions" && (
        <div className="grid md:grid-cols-2 gap-4 fade-up" data-testid="district-actions">
          {actions.map((a, i) => (
            <div key={i} className="panel p-5 flex items-start gap-4" data-testid={`action-${i}`}>
              <AlertTriangle size={18} className="text-[var(--saffron)] mt-1" />
              <div className="flex-1">
                <Badge status={a.severity} />
                <button
                  type="button"
                  className="block text-sm font-medium mt-2 text-left"
                  onClick={() => {
                    const mid = resolveActionMetric(a.metric);
                    drill.setDrill({ metricId: mid });
                    nav(hrefFor(mid, { district: a.district || district }));
                  }}
                >
                  {a.title}
                </button>
                <div className="flex flex-wrap gap-2 mt-3">
                  <Link
                    className="btn-ghost px-3 py-1 text-[11px]"
                    to={hrefFor(resolveActionMetric(a.metric), { district: a.district || district })}
                    data-testid={`action-open-metric-${i}`}
                  >
                    Open metric
                  </Link>
                  <button className="btn-ghost px-3 py-1 text-[11px]" data-testid={`assign-${i}`}
                    disabled={assigning === i} onClick={() => assignAction(a, i)}>
                    {assigning === i ? "Assigning…" : "Assign to SRO"}
                  </button>
                </div>
              </div>
            </div>
          ))}
          {!actions.length && <div className="text-sm text-[var(--text-3)]">No priority actions in this district.</div>}
        </div>
      )}
    </div>
  );
}
