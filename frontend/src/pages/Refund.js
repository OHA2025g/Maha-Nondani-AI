import React, { useState } from "react";
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  LineChart, Line, Cell, PieChart, Pie,
} from "recharts";
import useFetch from "../lib/useFetch";
import api from "../lib/api";
import { PageHeader, Panel, KpiCard, Loader, LoadError, Badge, TabNav, DataTable, ExportBtn, CHART, tooltipStyle } from "../components/kit";
import { fmtNum, fmtPct } from "../lib/api";
import MaharashtraMap from "../components/MaharashtraMap";

const TABS = [
  { id: "overview", label: "Command Centre" },
  { id: "financial", label: "Financial Funnel" },
  { id: "cases", label: "Case Register" },
  { id: "workspace", label: "SLA Workspace" },
];

export default function Refund() {
  const { data, loading, error, refetch } = useFetch("/refund/overview");
  const { data: cases } = useFetch("/refund/cases");
  const [tab, setTab] = useState("overview");
  const [ws, setWs] = useState(null);
  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;
  const slaColors = { "On Track": "#10B981", "At Risk": "#F97316", Breached: "#EF4444" };

  return (
    <div>
      <PageHeader testid="refund-header" title="Refund & Adjudication Analytics"
        subtitle="End-to-end visibility into pendency, ageing, SLA-breach risk and the refund financial funnel."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="rf-pending" label="Pending Cases" value={fmtNum(k.pending_cases)} sub="open" accent={CHART.primary} />
        <KpiCard testid="rf-amount" label="Pending Amount" value={"₹" + k.pending_amount_cr + " Cr"} sub="blocked funds" accent={CHART.gold} />
        <KpiCard testid="rf-sla" label="SLA Compliance" value={fmtPct(k.sla_compliance)} sub="within SLA" trend={-2.4} accent={CHART.green} />
        <KpiCard testid="rf-90" label=">90 Days" value={fmtNum(k.over_90_days)} sub="aged cases" accent={CHART.red} />
        <KpiCard testid="rf-disposal" label="Avg Disposal" value={k.avg_disposal_days + " d"} sub="turnaround" trend={-3.1} />
        <KpiCard testid="rf-unpaid" label="Approved Unpaid" value={"₹" + k.approved_unpaid_cr + " Cr"} sub="awaiting payment" accent={CHART.saffron} />
        <KpiCard testid="rf-breach" label="Breach Rate" value={fmtPct(k.breach_rate)} sub="SLA breached" accent={CHART.red} />
        <KpiCard testid="rf-total" label="Case Register" value={fmtNum(cases?.length || 0)} sub="all statuses" accent={CHART.primary} />
      </div>

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="refund-tabs" />

      {tab === "overview" && (
        <div className="grid lg:grid-cols-3 gap-4 md:gap-6 fade-up">
          <Panel testid="pendency-map" className="lg:col-span-2" title="Pendency Map" subtitle="Pending refund/adjudication cases by district">
            <MaharashtraMap
              variant="choropleth"
              points={data.pendency_map}
              valueKey="pending"
              unit=""
              scale={[[0, "#DBEAFE"], [2, "#FBBF24"], [4, "#F97316"], [6, "#EF4444"]]}
            />
          </Panel>
          <Panel testid="ageing-stack" title="Ageing Distribution" subtitle="Pending cases by age bucket">
            <ResponsiveContainer width="100%" height={340}>
              <BarChart data={data.ageing} margin={{ left: -15, right: 10 }}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="bucket" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="count" radius={[5, 5, 0, 0]}>
                  {data.ageing.map((d, i) => <Cell key={i} fill={i === 3 ? CHART.red : i === 2 ? CHART.saffron : i === 1 ? CHART.gold : CHART.green} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Panel>
          <Panel testid="disposal-trend" className="lg:col-span-3" title="Applications vs Disposal Trend" subtitle="Monthly intake and clearance">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={data.trend} margin={{ left: -10, right: 10 }}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="month" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Line type="monotone" dataKey="received" stroke={CHART.primary} strokeWidth={2.5} dot={false} name="Received" />
                <Line type="monotone" dataKey="disposed" stroke={CHART.green} strokeWidth={2.5} dot={false} name="Disposed" />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </LineChart>
            </ResponsiveContainer>
          </Panel>
        </div>
      )}

      {tab === "financial" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <Panel testid="refund-funnel" title="Refund Process Funnel" subtitle="Cases by processing stage">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={data.funnel} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid stroke={CHART.grid} horizontal={false} />
                <XAxis type="number" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis type="category" dataKey="stage" stroke={CHART.axis} fontSize={11} width={90} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                  {data.funnel.map((d, i) => <Cell key={i} fill={CHART.series[i % 7]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Panel>
          <Panel testid="sla-distribution" title="SLA Risk Distribution" subtitle="Cases by SLA status">
            <ResponsiveContainer width="100%" height={320}>
              <PieChart>
                <Pie data={data.sla_dist} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={110} innerRadius={60} paddingAngle={3}>
                  {data.sla_dist.map((d, i) => <Cell key={i} fill={slaColors[d.status]} />)}
                </Pie>
                <Tooltip {...tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </Panel>
        </div>
      )}

      {tab === "cases" && (
        <Panel testid="case-register" title="Refund & Adjudication Case Register" subtitle="Sorted by ageing · click for workspace" className="fade-up">
          <div className="max-h-[540px] overflow-y-auto scroll-thin">
            <DataTable testid="refund-cases-table" rowKey="id" onRow={async (r) => {
              const id = r.id || r.case_id || r.case_no;
              const { data: d } = await api.get(`/wave/refund/workspace/${encodeURIComponent(id)}`);
              setWs(d); setTab("workspace");
            }} columns={[
              { key: "case_no", label: "Case" }, { key: "district", label: "District" },
              { key: "type", label: "Type" },
              { key: "amount_lakh", label: "Amount ₹L" },
              { key: "age_days", label: "Age", render: (r) => <span style={{ color: r.age_days > 90 ? "#EF4444" : r.age_days > 60 ? "#F97316" : "#94A3B8" }}>{r.age_days}d</span> },
              { key: "stage", label: "Stage" },
              { key: "sla_status", label: "SLA", render: (r) => <Badge status={r.sla_status} /> },
              { key: "status", label: "Status", render: (r) => <Badge status={r.status} /> },
            ]} rows={cases || []} />
          </div>
        </Panel>
      )}

      {tab === "workspace" && (
        <Panel title="Refund case workspace" subtitle={ws ? `Case ${ws.case_no || ws.id}` : "Select a case from the register"}>
          {!ws && <div className="text-sm text-[var(--text-3)]">Open a case from the Case Register tab.</div>}
          {ws && (
            <div className="space-y-3 text-sm">
              <div className="flex gap-2 items-center"><Badge status={ws.sla_status || (ws.sla?.breached ? "Breached" : "On Track")} /> SLA hours left: {ws.sla?.hours_remaining}</div>
              <div>Maker-checker required: {ws.maker_checker?.required ? "Yes" : "No"} · Maker: {ws.maker_checker?.maker || "—"}</div>
              <div>Treasury reconciled: {ws.treasury?.reconciled ? "Yes" : "No"}</div>
              <div>Reason: {ws.reason_analytics?.primary} ({ws.reason_analytics?.theme})</div>
              <button className="btn-primary px-3 py-1.5 text-xs" onClick={() => api.post(`/wave/refund/escalate/${ws.id || ws.case_no}`)}>Escalate SLA</button>
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
