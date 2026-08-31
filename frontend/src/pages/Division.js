import React, { useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import api, { fmtCr, fmtNum, fmtPct, downloadExport } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useDrill } from "../lib/drillContext";
import { OVERVIEW_KPI_METRICS, resolveActionMetric } from "../lib/drillLinks";
import { useMetricHref } from "../lib/metricLinks";
import { IGR_DIVISIONS, districtCommandPath, sroCommandPath } from "../lib/modules";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import MaharashtraMap from "../components/MaharashtraMap";
import { AlertTriangle, Download } from "lucide-react";
import RankedBar from "@/components/viz/RankedBar";
import TrendChart from "@/components/viz/TrendChart";
import DivergingBar from "@/components/viz/DivergingBar";

const TABS = [
  { id: "overview", label: "Division Overview" },
  { id: "districts", label: "District league" },
  { id: "sros", label: "SRO command" },
  { id: "actions", label: "JDR actions" },
];

export default function Division() {
  const { user, setPreviewDivision } = useAuth();
  const nav = useNavigate();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTab] = useState("overview");
  const [assigning, setAssigning] = useState(null);

  const nativeDivision = user?.division || user?.jurisdiction?.division || "Pune";
  const requested = searchParams.get("division");
  const isNativeDig = user?.role === "DIG";
  const division = isNativeDig ? nativeDivision : (requested || "Pune");

  useEffect(() => {
    if (isNativeDig && requested && requested !== nativeDivision) {
      setSearchParams({}, { replace: true });
    }
  }, [isNativeDig, requested, nativeDivision, setSearchParams]);

  useEffect(() => {
    drill.setDrill({
      fy: drill.fy || "2025-26",
      geoLevel: "division",
      geoKey: division,
      division,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [division]);

  const fy = drill.fy || "2025-26";
  const { data: overview, loading, error, refetch } = useFetch(`/executive/overview?fy=${encodeURIComponent(fy)}`);
  const { data: drillPack, loading: drillLoading } = useFetch(
    `/executive/drill/division/${encodeURIComponent(division)}?fy=${encodeURIComponent(fy)}`,
  );
  const { data: sroRows } = useFetch("/office/sros");

  if (user?.role === "JDR") {
    return <Navigate to="/district" replace />;
  }
  if (user?.role === "SRO") {
    return <Navigate to="/sro" replace />;
  }
  if (user?.role && user.role !== "DIG" && user.role !== "IGR-HQ") {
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

  const geo = (data.geo || []).filter((p) => {
    if (division && p.division !== division) return false;
    if (drill.slices?.urbanRural === "urban") return p.tier1;
    if (drill.slices?.urbanRural === "rural") return !p.tier1;
    return true;
  });
  const league = (data.league || []).filter((r) => !division || r.division === division);
  const actions = (data.priority_actions || []).filter((a) => !division || a.division === division);
  const sros = (Array.isArray(sroRows) ? sroRows : []).filter((s) => !division || s.division === division);
  const movers = [
    ...(data.movers?.gainers || []),
    ...(data.movers?.losers || []),
  ].filter((r) => !division || r.division === division);

  const hrefFor = (id, extra = {}) => toMetric(id, { fy, division, ...extra });

  const selectDistrict = (name) => {
    drill.setDrill({ geoLevel: "district", geoKey: name, division, district: name });
    nav(districtCommandPath(name));
  };
  const selectSro = (row) => {
    const code = row?.code || row;
    const dist = row?.district;
    const office = row?.name || row?.code || row;
    drill.setDrill({ geoLevel: "sro", geoKey: code, division, district: dist, sro: code });
    nav(sroCommandPath(dist, office));
  };

  const assignAction = async (a, i) => {
    setAssigning(i);
    try {
      const { data: created } = await api.post("/cases", {
        title: a.title,
        module: "executive",
        severity: a.severity,
        division: a.division,
        district: a.district,
        metric: resolveActionMetric(a.metric),
        owner: a.owner,
      });
      if (created?.id && user?.email) {
        await api.post(`/cases/${created.id}/assign`, {
          assignee: user.email,
          note: "Assigned from Division Command Centre",
        });
      }
    } finally {
      setAssigning(null);
    }
  };

  const kpiDefs = [
    { testid: "kpi-revenue", key: "net_revenue_cr", label: "Net Revenue (YTD)", value: fmtCr(kpiVal("net_revenue_cr")), sub: `of ${division} target ${fmtCr(kpiVal("target_cr", k.target_cr))}`, trend: 4.6, accent: CHART.gold },
    { testid: "kpi-achievement", key: "achievement", label: "Target Achievement", value: fmtPct(kpiVal("achievement")), sub: "of division annual target", trend: kpiVal("achievement") > 95 ? 2.1 : -3.2 },
    { testid: "kpi-registrations", key: "registrations", label: "Registrations", value: fmtNum(kpiVal("registrations")), sub: "in this division", trend: 6.2, accent: CHART.green },
    { testid: "kpi-online", key: "online_share", label: "Online Share", value: fmtPct(kpiVal("online_share")), sub: "digital journeys", trend: 3.4, accent: CHART.teal },
    { testid: "kpi-sla", key: "sla_compliance", label: "SLA Compliance", value: fmtPct(kpiVal("sla_compliance")), sub: "offices in division", trend: 1.1, accent: CHART.primary },
    { testid: "kpi-pendency", key: "pendency", label: "Pendency", value: fmtNum(kpiVal("pendency")), sub: "open items in division", trend: -5.4, accent: CHART.saffron },
    { testid: "kpi-risk", key: "risk_index", label: "Risk Index", value: kpiVal("risk_index"), sub: "division composite", trend: -2.2, accent: CHART.red },
    { testid: "kpi-availability", key: "availability", label: "System Availability", value: fmtPct(kpiVal("availability")), sub: "shared statewide (SYS-01)", trend: 0.2, accent: CHART.green },
  ];

  const runRate = data.run_rate;

  return (
    <div>
      <PageHeader
        testid="division-header"
        title={`${division} Division Command Centre`}
        subtitle={`DIG view · FY ${data.fy || fy} · District and SRO grain. Statewide rollups are on the HQ Command Centre.`}
        actions={(
          <div className="flex items-center gap-2">
            {user?.role === "IGR-HQ" && (
              <select
                className="btn-ghost text-xs px-2 py-1.5"
                value={division}
                data-testid="division-picker"
                onChange={(e) => {
                  const d = e.target.value;
                  setPreviewDivision(d);
                  setSearchParams({ division: d });
                }}
              >
                {IGR_DIVISIONS.map((d) => <option key={d} value={d}>{d}</option>)}
              </select>
            )}
            <select className="btn-ghost text-xs px-2 py-1.5" value={fy} onChange={(e) => drill.setFy(e.target.value)} data-testid="fy-select">
              <option>2025-26</option>
              <option>2024-25</option>
            </select>
            <button className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5" data-testid="export-brief"
              onClick={() => downloadExport(
                user?.role === "IGR-HQ" ? `/export/executive.pdf?division=${encodeURIComponent(division)}` : "/export/executive.pdf",
                "division_brief.pdf",
              )}>
              <Download size={13} /> Brief
            </button>
          </div>
        )}
      />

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

      <InsightPack module="executive" data={data} grain={division} />

      {runRate && (
        <div className="panel p-4 mb-4 text-sm text-[var(--text-2)] flex flex-wrap gap-4" data-testid="run-rate">
          <span>Run-rate pace: <strong className="text-[var(--text)]">{fmtCr(runRate.monthly_pace_cr)}/mo</strong></span>
          <span>Projected FY: <strong className="text-[var(--text)]">{fmtCr(runRate.projected_fy_cr)}</strong></span>
          <span>Gap to target: <strong className="text-[var(--text)]">{fmtCr(runRate.gap_to_target_cr)}</strong></span>
        </div>
      )}

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="division-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="division-revenue-trend"
            title={`${division} revenue vs target`}
            subtitle="Scoped series · ₹ Crore"
            ariaLabel="Division revenue versus target"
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
            testid="division-district-league"
            title="District achievement"
            subtitle="Click a district"
            ariaLabel="District achievement in division"
            rows={league.map((r) => ({ name: r.name, value: r.achievement, division: r.division }))}
            onSelect={(r) => r?.name && selectDistrict(r.name)}
          />
          <Panel testid="division-map" className="lg:col-span-3" title={`${division} districts`} subtitle="Map clipped to this division">
            <MaharashtraMap
              variant="choropleth"
              clipToPoints
              mapTitle={`${division} · DISTRICTS`}
              points={geo}
              valueKey="achievement"
              unit="%"
              active={drill.geoLevel === "district" ? drill.geoKey : null}
              onSelect={(p) => selectDistrict(p.name)}
              scale={[[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
            />
          </Panel>
          <Panel testid="division-urban-rural" className="lg:col-span-3" title="Urban vs rural in this division" subtitle="REG-05 / REG-06 grain · click to slice the map">
            <div className="grid sm:grid-cols-2 gap-3 text-sm">
              {[
                { id: "urban", label: "Urban revenue", value: fmtCr(data.urban_rural?.urban_revenue_cr) },
                { id: "rural", label: "Rural revenue", value: fmtCr(data.urban_rural?.rural_revenue_cr) },
                { id: "urban", label: "Urban registrations", value: fmtNum(data.urban_rural?.urban_regs) },
                { id: "rural", label: "Rural registrations", value: fmtNum(data.urban_rural?.rural_regs) },
              ].map((row, i) => (
                <button
                  type="button"
                  key={`${row.label}-${i}`}
                  className="panel p-3 flex justify-between text-left"
                  onClick={() => drill.setSlice("urbanRural", row.id)}
                >
                  <span>{row.label}</span><strong>{row.value}</strong>
                </button>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {tab === "districts" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <DataTable
            testid="division-district-table"
            rowKey="name"
            onRow={(r) => selectDistrict(r.name)}
            rows={[...league].sort((a, b) => b.achievement - a.achievement)}
            columns={[
              { key: "name", label: "District" },
              { key: "revenue_cr", label: "₹ Cr", render: (r) => fmtNum(r.revenue_cr) },
              { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%` },
              { key: "growth_yoy", label: "YoY %", render: (r) => `${r.growth_yoy ?? "—"}%` },
              {
                key: "open_metric",
                label: "Metric",
                render: (r) => (
                  <Link
                    className="btn-ghost text-[11px] px-2 py-0.5"
                    to={hrefFor("REV-08", { district: r.name })}
                    data-testid={`dig-open-metric-${r.name}`}
                    onClick={(e) => e.stopPropagation()}
                  >
                    Open REV-08
                  </Link>
                ),
              },
            ]}
          />
          <DivergingBar
            testid="division-movers"
            title="District movers"
            subtitle="YoY vs zero"
            ariaLabel="Division district movers"
            mid={0}
            rows={movers.map((r) => ({ name: r.name, value: r.growth_yoy, division: r.division }))}
            onSelect={(r) => r?.name && selectDistrict(r.name)}
          />
        </div>
      )}

      {tab === "sros" && (
        <Panel testid="division-sro-table" title="SRO command" subtitle="Filter value is office code">
          <DataTable
            rowKey="code"
            onRow={(r) => selectSro(r)}
            rows={[...sros].sort((a, b) => (b.utilisation || 0) - (a.utilisation || 0))}
            columns={[
              { key: "code", label: "Code" },
              { key: "name", label: "Office" },
              { key: "district", label: "District" },
              { key: "utilisation", label: "Util %", render: (r) => `${r.utilisation ?? "—"}` },
              { key: "wait_p50", label: "Wait P50", render: (r) => r.wait_p50 != null ? `${r.wait_p50}m` : "—" },
              { key: "wait_p95", label: "Wait P95", render: (r) => r.wait_p95 != null ? `${r.wait_p95}m` : "—" },
              { key: "backlog", label: "Backlog" },
              {
                key: "open_metric",
                label: "Metric",
                render: (r) => (
                  <Link
                    className="btn-ghost text-[11px] px-2 py-0.5"
                    to={hrefFor("CAP-02", { district: r.district, sro: r.code })}
                    data-testid={`dig-sro-metric-${r.code}`}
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
        <div className="grid md:grid-cols-2 gap-4 fade-up" data-testid="division-actions">
          {actions.map((a, i) => (
            <div key={i} className="panel p-5 flex items-start gap-4" data-testid={`action-${i}`}>
              <div className="h-10 w-10 rounded-lg flex items-center justify-center shrink-0">
                <AlertTriangle size={18} className="text-[var(--saffron)]" />
              </div>
              <div className="flex-1">
                <div className="flex items-center justify-between gap-2">
                  <Badge status={a.severity} />
                  <span className="text-[11px] text-[var(--text-3)]">{a.district}</span>
                </div>
                <button
                  type="button"
                  className="text-sm text-[var(--text)] mt-2 font-medium text-left"
                  onClick={() => {
                    const mid = resolveActionMetric(a.metric);
                    drill.setDrill({ metricId: mid, geoLevel: "district", geoKey: a.district, district: a.district, division: a.division || division });
                    nav(hrefFor(mid, { district: a.district }));
                  }}
                >
                  {a.title}
                </button>
                <div className="flex items-center justify-between mt-3 text-xs text-[var(--text-3)]">
                  <Link
                    className="btn-ghost px-3 py-1 text-[11px]"
                    to={hrefFor(resolveActionMetric(a.metric), { district: a.district })}
                    data-testid={`action-open-metric-${i}`}
                  >
                    Open metric
                  </Link>
                  <button className="btn-ghost px-3 py-1 text-[11px]" data-testid={`assign-${i}`}
                    disabled={assigning === i} onClick={() => assignAction(a, i)}>
                    {assigning === i ? "Assigning…" : "Assign to JDR"}
                  </button>
                </div>
              </div>
            </div>
          ))}
          {!actions.length && <div className="text-sm text-[var(--text-3)]">No priority actions in this division.</div>}
        </div>
      )}
    </div>
  );
}
