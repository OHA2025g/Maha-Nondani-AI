import React, { useEffect } from "react";
import { Navigate, Link, useNavigate, useSearchParams } from "react-router-dom";
import useFetch from "../lib/useFetch";
import api, { fmtCr, fmtNum, fmtPct, downloadExport } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useDrill } from "../lib/drillContext";
import { useDrillPayload } from "../components/DrillInspector";
import { OVERVIEW_KPI_METRICS, SYSTEM_TO_METRIC, resolveActionMetric } from "../lib/drillLinks";
import { useMetricHref } from "../lib/metricLinks";
import { defaultSroOffice } from "../lib/modules";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART } from "../components/kit";
import InsightPack from "../components/InsightPack";
import MaharashtraMap from "../components/MaharashtraMap";
import { AlertTriangle, Download } from "lucide-react";
import RankedBar from "@/components/viz/RankedBar";
import DivergingBar from "@/components/viz/DivergingBar";
import TrendChart from "@/components/viz/TrendChart";
import CatBar from "@/components/viz/CatBar";
import ScatterPlot from "@/components/viz/ScatterPlot";
import Donut from "@/components/viz/Donut";

function BenchmarkPanel({ onPeer }) {
  const [rows, setRows] = React.useState([]);
  useEffect(() => {
    api.get("/wave/executive/benchmarks").then((r) => setRows(r.data.peers || [])).catch(() => {});
  }, []);
  return (
    <RankedBar
      testid="peer-benchmarks"
      title="National / peer benchmarks (sandbox)"
      subtitle="Self highlighted"
      ariaLabel="Peer achievement ranked bars"
      rows={rows.map((r) => ({
        name: r.state,
        value: r.achievement,
        self: r.self,
        state: r.state,
        achievement: r.achievement,
      }))}
      highlightKey="self"
      onSelect={(r) => onPeer && onPeer(r.state || r.name)}
      table={{
        rowKey: "state",
        onRow: (r) => onPeer && onPeer(r.state),
        rows,
        columns: [
          { key: "state", label: "State / peer" },
          { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%${r.self ? " (self)" : ""}` },
        ],
      }}
    />
  );
}

const TABS = [
  { id: "overview", label: "Statewide Overview" },
  { id: "revenue", label: "Revenue & Targets" },
  { id: "geo", label: "Geographic Intelligence" },
  { id: "league", label: "League & Mix" },
  { id: "actions", label: "Priority Actions" },
  { id: "digest", label: "Daily Digest" },
];

function dim(active, match) {
  if (!active) return 1;
  return match ? 1 : 0.35;
}

export default function Executive() {
  const { user, role, previewDivision, previewDistrict, previewOffice } = useAuth();
  const drill = useDrill();
  const toMetric = useMetricHref();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { data, loading, error, refetch } = useFetch(`/executive/overview?fy=${encodeURIComponent(drill.fy)}`);
  const { data: digest } = useFetch("/executive/digest");
  const { data: scoped } = useDrillPayload();
  const [tab, setTab] = React.useState("overview");
  const [assigning, setAssigning] = React.useState(null);

  useEffect(() => {
    const metric = searchParams.get("metric");
    const district = searchParams.get("district");
    const tabQ = searchParams.get("tab");
    if (metric) drill.setDrill({ metricId: metric });
    if (district) drill.setDrill({ geoLevel: "district", geoKey: district });
    if (tabQ && tabQ !== "mis") setTab(tabQ);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (drill.requestedTab && drill.requestedTab !== "mis") {
      setTab(drill.requestedTab);
      drill.consumeTab();
    } else if (drill.requestedTab === "mis") {
      drill.consumeTab();
    }
  }, [drill.requestedTab, drill]);

  if (user?.role === "DIG" || (user?.role === "IGR-HQ" && role === "DIG")) {
    const q = previewDivision ? `?division=${encodeURIComponent(previewDivision)}` : "";
    return <Navigate to={`/division${q}`} replace />;
  }
  if (user?.role === "JDR" || (user?.role === "IGR-HQ" && role === "JDR")) {
    const q = previewDistrict ? `?district=${encodeURIComponent(previewDistrict)}` : "";
    return <Navigate to={`/district${q}`} replace />;
  }
  if (user?.role === "SRO" || (user?.role === "IGR-HQ" && role === "SRO")) {
    const dist = previewDistrict || "Pune";
    const office = previewOffice || defaultSroOffice(dist);
    return <Navigate to={`/sro?district=${encodeURIComponent(dist)}&office=${encodeURIComponent(office)}`} replace />;
  }

  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;

  const kSource = (drill.active && scoped?.kpis) ? scoped.kpis : data.kpis;
  const k = kSource;
  const runRate = (drill.active && scoped?.run_rate) ? scoped.run_rate : data.run_rate;
  const trend = data.trend || [];
  const divisions = data.divisions || [];
  const geoAll = data.geo || [];
  const geo = geoAll.filter((p) => {
    if (drill.slices.urbanRural === "urban") return p.tier1;
    if (drill.slices.urbanRural === "rural") return !p.tier1;
    if (drill.geoLevel === "division") return p.division === drill.geoKey;
    if (drill.geoLevel === "district") return p.name === drill.geoKey || p.division === drill.division;
    return true;
  });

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
          note: "Assigned from Command Centre",
        });
      }
    } finally {
      setAssigning(null);
    }
  };

  const meta = (key) => (k[key] && typeof k[key] === "object" && k[key].meta ? k[key].meta : k._meta?.[key]);
  const kpiVal = (key, fallback) => {
    const v = k[key];
    if (v && typeof v === "object" && "value" in v) return v.value;
    return fallback ?? v;
  };

  const selectMetric = (id) => drill.setMetricId(id);
  const selectDivision = (name) => drill.setDrill({ geoLevel: "division", geoKey: name });
  const selectDistrict = (name, division) => drill.setDrill({ geoLevel: "district", geoKey: name, division });

  const kpiDefs = [
    { testid: "kpi-revenue", key: "net_revenue_cr", label: "Net Revenue (YTD)", value: fmtCr(kpiVal("net_revenue_cr")), sub: `Target ${fmtCr(kpiVal("target_cr", data.kpis.target_cr))}`, trend: 4.6, accent: CHART.gold },
    { testid: "kpi-achievement", key: "achievement", label: "Target Achievement", value: fmtPct(kpiVal("achievement")), sub: "of annual target", trend: kpiVal("achievement") > 95 ? 2.1 : -3.2 },
    { testid: "kpi-registrations", key: "registrations", label: "Registrations", value: fmtNum(kpiVal("registrations")), sub: "statewide", trend: 6.2, accent: CHART.green },
    { testid: "kpi-online", key: "online_share", label: "Online Share", value: fmtPct(kpiVal("online_share")), sub: "digital journeys", trend: 3.4, accent: CHART.teal },
    { testid: "kpi-sla", key: "sla_compliance", label: "SLA Compliance", value: fmtPct(kpiVal("sla_compliance")), sub: "service levels", trend: 1.1, accent: CHART.primary },
    { testid: "kpi-pendency", key: "pendency", label: "Pendency", value: fmtNum(kpiVal("pendency")), sub: "open items", trend: -5.4, accent: CHART.saffron },
    { testid: "kpi-risk", key: "risk_index", label: "Risk Index", value: kpiVal("risk_index"), sub: "composite", trend: -2.2, accent: CHART.red },
    { testid: "kpi-availability", key: "availability", label: "System Availability", value: fmtPct(kpiVal("availability")), sub: "i-SARITA + payments", trend: 0.2, accent: CHART.green },
  ];

  return (
    <div>
      <PageHeader testid="executive-header" title="IGR Executive Command Centre"
        subtitle={`Scoped as ${role || user?.role} · FY ${data.fy || drill.fy} · Click any KPI or chart to link the rest of the page.`}
        actions={
          <div className="flex items-center gap-2">
            <select className="btn-ghost text-xs px-2 py-1.5" value={drill.fy} onChange={(e) => drill.setFy(e.target.value)} data-testid="fy-select">
              <option>2025-26</option>
              <option>2024-25</option>
            </select>
            <button className="btn-ghost text-xs px-3 py-1.5 flex items-center gap-1.5" data-testid="export-brief"
              onClick={() => downloadExport("/export/executive.pdf", "executive_brief.pdf")}>
              <Download size={13} /> Brief
            </button>
            <ExportBtn />
          </div>
        } />

      {data.degraded && (
        <div className="mb-4 panel p-3 text-sm flex items-start gap-2 border border-[var(--med)]/40" data-testid="analytics-degraded" role="status">
          <AlertTriangle size={16} className="text-[var(--med)] mt-0.5 shrink-0" />
          <span>{data.degrade_reason || "Analytics degraded — district mart unavailable. Auth and work queue remain available."}</span>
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
            onExplain={() => selectMetric(OVERVIEW_KPI_METRICS[c.key])}
            href={toMetric(OVERVIEW_KPI_METRICS[c.key])}
          />
        ))}
      </div>

      <InsightPack module="executive" data={data} grain="statewide" />

      {runRate && (
        <div className="panel p-4 mb-4 text-sm text-[var(--text-2)] flex flex-wrap gap-4" data-testid="run-rate">
          <span>Run-rate pace: <strong className="text-[var(--text)]">{fmtCr(runRate.monthly_pace_cr)}/mo</strong></span>
          <span>Projected FY: <strong className="text-[var(--text)]">{fmtCr(runRate.projected_fy_cr)}</strong></span>
          <span>Gap to target: <strong className="text-[var(--text)]">{fmtCr(runRate.gap_to_target_cr)}</strong></span>
        </div>
      )}

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="executive-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <TrendChart
            testid="revenue-trend"
            title="Revenue vs Target Trend"
            subtitle="Click a month to slice KPIs · ₹ Crore"
            ariaLabel="Revenue versus target trend"
            className="lg:col-span-2"
            rows={trend}
            xKey="period"
            height={300}
            kind="composed"
            series={[
              { key: "revenue", type: "area", name: "Revenue" },
              { key: "target", type: "line", name: "Target", dashed: true },
            ]}
            onSelect={(label) => drill.setSlice("period", label)}
          />

          <Panel testid="system-health" title="System Health & Trust" subtitle="Click a source system">
            <div className="space-y-3">
              {(data.health || []).map((h) => (
                <button
                  type="button"
                  key={h.name}
                  data-testid={`health-${h.name}`}
                  onClick={() => {
                    drill.setSlice("system", h.name);
                    drill.setDrill({ metricId: SYSTEM_TO_METRIC[h.name] || "SYS-01" });
                  }}
                  className="w-full flex items-center justify-between p-3 rounded-lg bg-[var(--surface)] text-left"
                  style={{ opacity: dim(drill.slices.system, drill.slices.system === h.name) }}
                >
                  <div className="flex items-center gap-2.5">
                    <span className="h-2.5 w-2.5 rounded-full pulse-dot" style={{ background: h.status === "Healthy" ? "#10B981" : "#FBBF24" }} />
                    <span className="text-sm text-[var(--text-2)]">{h.name}</span>
                  </div>
                  <span className="font-mono text-sm font-bold text-[var(--text)]">{h.value}%</span>
                </button>
              ))}
            </div>
          </Panel>

          <CatBar
            testid="division-rollup"
            className="lg:col-span-3"
            title="Division Performance Rollup"
            subtitle="Click a bar to drill districts"
            ariaLabel="Division achievement bars"
            rows={divisions}
            nameKey="division"
            valueKey="achievement"
            height={280}
            onSelect={(r) => (r?.division || r?.name) && selectDivision(r.division || r.name)}
          />
        </div>
      )}

      {tab === "revenue" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <CatBar
            testid="division-revenue"
            title="Revenue by Division"
            subtitle="Click a division · ₹ Crore"
            ariaLabel="Revenue and target by division"
            rows={divisions}
            nameKey="division"
            layout="vertical"
            height={320}
            yAxisWidth={90}
            bars={[
              { key: "revenue_cr", name: "Revenue ₹Cr" },
              { key: "target_cr", name: "Target ₹Cr" },
            ]}
            onSelect={(r) => (r?.division || r?.name) && selectDivision(r.division || r.name)}
          />
          <Panel testid="urban-rural" title="Urban vs Rural" subtitle="Click a row to filter the map">
            <div className="space-y-3 text-sm">
              {[
                { id: "urban", label: "Urban revenue", value: fmtCr(data.urban_rural?.urban_revenue_cr) },
                { id: "rural", label: "Rural revenue", value: fmtCr(data.urban_rural?.rural_revenue_cr) },
                { id: "urban", label: "Urban regs", value: fmtNum(data.urban_rural?.urban_regs) },
                { id: "rural", label: "Rural regs", value: fmtNum(data.urban_rural?.rural_regs) },
              ].map((row, i) => (
                <button type="button" key={`${row.label}-${i}`} className="w-full flex justify-between"
                  style={{ opacity: dim(drill.slices.urbanRural, drill.slices.urbanRural === row.id) }}
                  onClick={() => drill.setSlice("urbanRural", row.id)}>
                  <span>{row.label}</span><strong>{row.value}</strong>
                </button>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {tab === "geo" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="geo-map" className="lg:col-span-2" title="District Revenue Achievement Map" subtitle="Click a district on the Maharashtra map">
            <MaharashtraMap
              variant="choropleth"
              points={geo}
              valueKey="achievement"
              unit="%"
              active={drill.geoLevel === "district" ? drill.geoKey : null}
              onSelect={(p) => selectDistrict(p.name, p.division)}
              scale={[[0, "#EF4444"], [75, "#FBBF24"], [95, "#10B981"]]}
            />
          </Panel>
          <Panel testid="geo-table" title="District Table">
            <RankedBar
              framed={false}
              testid="district-ach-summary"
              ariaLabel="District achievement summary"
              rows={[...geo].sort((a, b) => b.achievement - a.achievement).slice(0, 8).map((r) => ({
                name: r.name, value: r.achievement,
              }))}
              nameKey="name"
              valueKey="value"
            />
            <div className="max-h-[440px] overflow-y-auto scroll-thin mt-4">
              <DataTable testid="district-table" rowKey="name" onRow={(r) => selectDistrict(r.name, r.division)} columns={[
                { key: "name", label: "District" },
                { key: "revenue_cr", label: "₹Cr", render: (r) => fmtNum(r.revenue_cr) },
                { key: "achievement", label: "Ach", render: (r) => <span style={{ color: r.achievement >= 95 ? "#10B981" : r.achievement >= 75 ? "#FBBF24" : "#EF4444" }}>{r.achievement}%</span> },
                { key: "risk_index", label: "Risk" },
              ]} rows={[...geo].sort((a, b) => b.revenue_cr - a.revenue_cr)} />
            </div>
          </Panel>
        </div>
      )}

      {tab === "league" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <ScatterPlot
            testid="league-scatter"
            title="League table"
            subtitle="Achievement × YoY growth"
            ariaLabel="League scatter achievement versus growth"
            rows={(data.league || []).slice(0, 15)}
            xKey="achievement"
            yKey="growth_yoy"
            nameKey="name"
            xName="Ach %"
            yName="YoY %"
            onSelect={(p) => p?.name && selectDistrict(p.name, p.division)}
            table={{
              rowKey: "name",
              onRow: (r) => selectDistrict(r.name, r.division),
              rows: (data.league || []).slice(0, 15),
              columns: [
                { key: "name", label: "District" },
                { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%` },
                { key: "growth_yoy", label: "YoY", render: (r) => `${r.growth_yoy}%` },
              ],
            }}
          />
          <Donut
            testid="article-mix"
            title="Article mix"
            subtitle="Click a slice"
            ariaLabel="Article mix share"
            rows={data.article_mix || []}
            nameKey="article"
            valueKey="share"
            height={260}
            onSelect={(d) => d?.article && drill.setSlice("article", d.article)}
          />
          <div className="lg:col-span-2">
            <DivergingBar
              testid="movers-diverging"
              title="Movers"
              subtitle="Gainers and losers vs zero YoY baseline"
              ariaLabel="District movers diverging bar"
              mid={0}
              rows={[
                ...(data.movers?.gainers || []).map((r) => ({ name: r.name, value: r.growth_yoy, division: r.division })),
                ...(data.movers?.losers || []).map((r) => ({ name: r.name, value: r.growth_yoy, division: r.division })),
              ]}
              onSelect={(r) => r?.name && selectDistrict(r.name, r.division)}
              table={{
                rowKey: "name",
                onRow: (r) => selectDistrict(r.name, r.division),
                rows: [
                  ...(data.movers?.gainers || []),
                  ...(data.movers?.losers || []),
                ],
                columns: [
                  { key: "name", label: "District" },
                  { key: "growth_yoy", label: "YoY %", render: (r) => `${r.growth_yoy}%` },
                ],
              }}
            />
          </div>
          <BenchmarkPanel onPeer={(state) => drill.setSlice("peer", state)} />
        </div>
      )}

      {tab === "actions" && (
        <div className="grid md:grid-cols-2 gap-4 fade-up">
          {(data.priority_actions || []).map((a, i) => (
            <div key={i} className="panel p-5 flex items-start gap-4" data-testid={`action-${i}`}
              style={{ opacity: dim(drill.district, !drill.district || drill.district === a.district) }}>
              <div className="h-10 w-10 rounded-lg flex items-center justify-center shrink-0" style={{ background: `${a.severity === "Critical" ? "#EF4444" : "#F97316"}22` }}>
                <AlertTriangle size={18} style={{ color: a.severity === "Critical" ? "#EF4444" : "#F97316" }} />
              </div>
              <div className="flex-1">
                <div className="flex items-center justify-between gap-2">
                  <Badge status={a.severity} />
                  <span className="text-[11px] text-[var(--text-3)]">{a.division}</span>
                </div>
                <button type="button" className="text-sm text-[var(--text)] mt-2 font-medium text-left"
                  onClick={() => {
                    selectDistrict(a.district, a.division);
                    const mid = resolveActionMetric(a.metric);
                    drill.setDrill({ metricId: mid });
                    navigate(toMetric(mid, { district: a.district, division: a.division }));
                  }}>
                  {a.title}
                </button>
                <div className="flex items-center justify-between mt-3 text-xs text-[var(--text-3)]">
                  <Link
                    className="btn-ghost px-3 py-1 text-[11px]"
                    to={toMetric(resolveActionMetric(a.metric), { district: a.district, division: a.division })}
                    data-testid={`action-open-metric-${i}`}
                  >
                    Open metric
                  </Link>
                  <button className="btn-ghost px-3 py-1 text-[11px]" data-testid={`assign-${i}`}
                    disabled={assigning === i} onClick={() => assignAction(a, i)}>
                    {assigning === i ? "Assigning…" : "Assign & Track"}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "digest" && (
        <Panel title="Auto-generated daily executive digest" subtitle={digest?.as_of}>
          <p className="text-[var(--text)] mb-3">{digest?.headline || "Loading…"}</p>
          <div className="text-sm text-[var(--text-2)] mb-4">Revenue {fmtCr(digest?.revenue_cr)} / Target {fmtCr(digest?.target_cr)} · Actions due: {digest?.actions_due}</div>
          <RankedBar
            framed={false}
            testid="digest-watchlist-chart"
            ariaLabel="Watchlist achievement summary"
            rows={(digest?.watchlist || []).map((r) => ({ name: r.name, value: r.achievement }))}
          />
          <div className="mt-4">
            <DataTable rowKey="name" onRow={(r) => selectDistrict(r.name, r.division)} rows={digest?.watchlist || []} columns={[
              { key: "name", label: "Watchlist district" },
              { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%` },
            ]} />
          </div>
        </Panel>
      )}
    </div>
  );
}
