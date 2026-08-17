import React, { useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  BarChart, Bar, Cell, Legend, PieChart, Pie,
} from "recharts";
import useFetch from "../lib/useFetch";
import api, { fmtCr, fmtNum, fmtPct, downloadExport } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useDrill } from "../lib/drillContext";
import { useDrillPayload } from "../components/DrillInspector";
import { OVERVIEW_KPI_METRICS, SYSTEM_TO_METRIC, ACTION_METRIC } from "../lib/drillLinks";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART, tooltipStyle } from "../components/kit";
import MaharashtraMap from "../components/MaharashtraMap";
import MisRegister from "./MisRegister";
import { AlertTriangle, Download } from "lucide-react";

function BenchmarkPanel({ onPeer }) {
  const [rows, setRows] = React.useState([]);
  useEffect(() => {
    api.get("/wave/executive/benchmarks").then((r) => setRows(r.data.peers || [])).catch(() => {});
  }, []);
  return (
    <DataTable rowKey="state" onRow={(r) => onPeer && onPeer(r.state)} rows={rows} columns={[
      { key: "state", label: "State / peer" },
      { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%${r.self ? " (self)" : ""}` },
    ]} />
  );
}

const TABS = [
  { id: "overview", label: "Statewide Overview" },
  { id: "mis", label: "KPI Register" },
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
  const { user, role } = useAuth();
  const drill = useDrill();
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
    if (tabQ) setTab(tabQ);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (drill.requestedTab) {
      setTab(drill.requestedTab);
      drill.consumeTab();
    }
  }, [drill.requestedTab, drill]);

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
        metric: a.metric,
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
          />
        ))}
      </div>

      {runRate && (
        <div className="panel p-4 mb-4 text-sm text-[var(--text-2)] flex flex-wrap gap-4" data-testid="run-rate">
          <span>Run-rate pace: <strong className="text-[var(--text)]">{fmtCr(runRate.monthly_pace_cr)}/mo</strong></span>
          <span>Projected FY: <strong className="text-[var(--text)]">{fmtCr(runRate.projected_fy_cr)}</strong></span>
          <span>Gap to target: <strong className="text-[var(--text)]">{fmtCr(runRate.gap_to_target_cr)}</strong></span>
        </div>
      )}

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="executive-tabs" />

      {tab === "mis" && <MisRegister />}

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="revenue-trend" className="lg:col-span-2" title="Revenue vs Target Trend" subtitle="Click a month to slice KPIs · ₹ Crore">
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={trend} margin={{ left: -10, right: 10, top: 10 }}
                onClick={(s) => s?.activeLabel && drill.setSlice("period", s.activeLabel)}>
                <defs>
                  <linearGradient id="gRev" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={CHART.primary} stopOpacity={0.5} />
                    <stop offset="100%" stopColor={CHART.primary} stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="period" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Area type="monotone" dataKey="revenue" stroke={CHART.primary} strokeWidth={2.5} fill="url(#gRev)" name="Revenue"
                  opacity={drill.slices.period ? 0.85 : 1} />
                <Area type="monotone" dataKey="target" stroke={CHART.gold} strokeWidth={1.5} strokeDasharray="5 4" fill="none" name="Target" />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </AreaChart>
            </ResponsiveContainer>
          </Panel>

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

          <Panel testid="division-rollup" className="lg:col-span-3" title="Division Performance Rollup" subtitle="Click a bar to drill districts">
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={divisions} margin={{ left: -10, right: 10 }}
                onClick={(s) => s?.activeLabel && selectDivision(s.activeLabel)}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="division" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="achievement" radius={[6, 6, 0, 0]} name="Achievement %">
                  {divisions.map((d, i) => (
                    <Cell key={i} fill={d.achievement >= 100 ? CHART.green : d.achievement >= 92 ? CHART.gold : CHART.red}
                      opacity={dim(drill.geoLevel === "division" || drill.division, (d.division === drill.geoKey || d.division === drill.division))} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Panel>
        </div>
      )}

      {tab === "revenue" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <Panel testid="division-revenue" title="Revenue by Division" subtitle="Click a division · ₹ Crore">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart layout="vertical" data={divisions} margin={{ left: 30 }}
                onClick={(s) => s?.activeLabel && selectDivision(s.activeLabel)}>
                <CartesianGrid stroke={CHART.grid} horizontal={false} />
                <XAxis type="number" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis type="category" dataKey="division" stroke={CHART.axis} fontSize={11} width={90} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="revenue_cr" fill={CHART.primary} radius={[0, 6, 6, 0]} name="Revenue ₹Cr">
                  {divisions.map((d, i) => (
                    <Cell key={i} fill={CHART.primary} opacity={dim(drill.geoLevel === "division" || drill.division, d.division === drill.geoKey || d.division === drill.division)} />
                  ))}
                </Bar>
                <Bar dataKey="target_cr" fill={CHART.gold} radius={[0, 6, 6, 0]} name="Target ₹Cr" />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </BarChart>
            </ResponsiveContainer>
          </Panel>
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
            <div className="max-h-[440px] overflow-y-auto scroll-thin">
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
          <Panel title="League table" subtitle="Click a district">
            <DataTable rowKey="name" onRow={(r) => selectDistrict(r.name, r.division)} rows={(data.league || []).slice(0, 15)} columns={[
              { key: "name", label: "District" },
              { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%` },
              { key: "growth_yoy", label: "YoY", render: (r) => `${r.growth_yoy}%` },
            ]} />
          </Panel>
          <Panel title="Article mix" subtitle="Click a slice" testid="article-mix">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={data.article_mix || []} dataKey="share" nameKey="article" outerRadius={90} label
                  onClick={(_, i) => {
                    const row = (data.article_mix || [])[i];
                    if (row) drill.setSlice("article", row.article);
                  }}>
                  {(data.article_mix || []).map((row, i) => (
                    <Cell key={i} fill={CHART.series[i % CHART.series.length]}
                      opacity={dim(drill.slices.article, drill.slices.article === row.article)} />
                  ))}
                </Pie>
                <Tooltip {...tooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          </Panel>
          <Panel title="Movers — gainers">
            <DataTable rowKey="name" onRow={(r) => selectDistrict(r.name, r.division)} rows={data.movers?.gainers || []} columns={[
              { key: "name", label: "District" },
              { key: "growth_yoy", label: "YoY %", render: (r) => `${r.growth_yoy}%` },
            ]} />
          </Panel>
          <Panel title="Movers — losers">
            <DataTable rowKey="name" onRow={(r) => selectDistrict(r.name, r.division)} rows={data.movers?.losers || []} columns={[
              { key: "name", label: "District" },
              { key: "growth_yoy", label: "YoY %", render: (r) => `${r.growth_yoy}%` },
            ]} />
          </Panel>
          <Panel title="National / peer benchmarks (sandbox)">
            <BenchmarkPanel onPeer={(state) => drill.setSlice("peer", state)} />
          </Panel>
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
                    drill.setDrill({ metricId: ACTION_METRIC[a.metric] || "REV-08" });
                  }}>
                  {a.title}
                </button>
                <div className="flex items-center justify-between mt-3 text-xs text-[var(--text-3)]">
                  <span>Owner: <span className="text-[var(--text-2)]">{a.owner}</span></span>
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
          <DataTable rowKey="name" onRow={(r) => selectDistrict(r.name, r.division)} rows={digest?.watchlist || []} columns={[
            { key: "name", label: "Watchlist district" },
            { key: "achievement", label: "Ach %", render: (r) => `${r.achievement}%` },
          ]} />
        </Panel>
      )}
    </div>
  );
}
