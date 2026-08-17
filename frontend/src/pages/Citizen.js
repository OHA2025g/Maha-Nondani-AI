import React, { useState } from "react";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  BarChart, Bar, Cell, PieChart, Pie,
} from "recharts";
import useFetch from "../lib/useFetch";
import { PageHeader, Panel, KpiCard, Loader, LoadError, TabNav, ExportBtn, DataTable, CHART, tooltipStyle } from "../components/kit";
import { fmtNum, fmtPct } from "../lib/api";

const TABS = [
  { id: "funnel", label: "Journey Funnel" },
  { id: "friction", label: "Friction Heatmap" },
  { id: "experience", label: "Experience & Grievance" },
  { id: "themes", label: "NLP Themes" },
];

const STAGES = ["Search", "Data Entry", "Payment", "Appointment", "Office Visit"];
const ISSUES = ["Errors", "Timeouts", "Abandonment", "Retries", "Grievances"];

function heatColor(v) {
  if (v >= 75) return "#EF4444";
  if (v >= 55) return "#F97316";
  if (v >= 35) return "#FBBF24";
  if (v >= 20) return "#3B82F6";
  return "#10B981";
}

export default function Citizen() {
  const { data, loading, error, refetch } = useFetch("/citizen/overview");
  const { data: griev } = useFetch("/wave/citizen/grievances");
  const { data: experiments } = useFetch("/wave/citizen/experiments");
  const [tab, setTab] = useState("funnel");
  if (loading) return <Loader />;
  if (error || !data) return <LoadError error={error} onRetry={refetch} />;
  const k = data.kpis;
  const maxF = Math.max(...data.funnel.map((f) => f.count));
  const cell = (st, iss) => data.frictions.find((f) => f.stage === st && f.issue === iss)?.value ?? 0;

  return (
    <div>
      <PageHeader testid="citizen-header" title="Citizen Journey & Experience Analytics"
        subtitle="Identify where citizens struggle across the service lifecycle and convert signals into governed service improvements."
        actions={<ExportBtn />} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4 mb-6">
        <KpiCard testid="cz-starts" label="Journey Starts" value={fmtNum(k.journey_starts)} sub="this period" accent={CHART.primary} />
        <KpiCard testid="cz-completion" label="Completion Rate" value={fmtPct(k.completion_rate)} sub="end-to-end" trend={2.3} accent={CHART.green} />
        <KpiCard testid="cz-abandon" label="Abandonment Rate" value={fmtPct(k.abandonment_rate)} sub="dropped off" trend={-1.8} accent={CHART.red} />
        <KpiCard testid="cz-ftr" label="First-Time-Right" value={fmtPct(k.first_time_right)} sub="no rework" trend={1.4} accent={CHART.gold} />
        <KpiCard testid="cz-journey" label="Avg Journey Time" value={k.avg_journey_days + " d"} sub="start → complete" trend={-0.6} />
        <KpiCard testid="cz-digital" label="Digital Completion" value={fmtPct(k.digital_completion)} sub="online" trend={4.1} accent={CHART.teal} />
        <KpiCard testid="cz-effort" label="Citizen Effort Index" value={k.effort_index} sub="lower is better" trend={-0.3} />
        <KpiCard testid="cz-csat" label="CSAT" value={k.csat + " / 5"} sub="satisfaction" trend={1.1} accent={CHART.green} />
      </div>

      <TabNav tabs={TABS} active={tab} onChange={setTab} testid="citizen-tabs" />

      {tab === "funnel" && (
        <Panel testid="journey-funnel" title="End-to-End Citizen Journey Funnel" subtitle="Conversion & drop-off across the registration lifecycle" className="fade-up">
          <div className="space-y-3">
            {data.funnel.map((s, i) => {
              const prev = i > 0 ? data.funnel[i - 1].count : s.count;
              const drop = i > 0 ? (100 - (s.count / prev) * 100).toFixed(1) : 0;
              return (
                <div key={i} data-testid={`journey-stage-${i}`}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-[var(--text-2)]">{s.stage}</span>
                    <span className="font-mono text-[var(--text)]">{fmtNum(s.count)}{i > 0 && <span className="text-[var(--crit)] ml-2 text-xs">-{drop}%</span>}</span>
                  </div>
                  <div className="h-8 rounded-lg bg-[var(--surface)] overflow-hidden">
                    <div className="h-full rounded-lg flex items-center px-3" style={{ width: `${(s.count / maxF) * 100}%`, background: `linear-gradient(90deg, ${CHART.primary}, ${CHART.gold})` }}>
                      <span className="text-[11px] font-semibold text-white">{((s.count / maxF) * 100).toFixed(0)}%</span>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </Panel>
      )}

      {tab === "friction" && (
        <Panel testid="friction-heatmap" title="Step-Wise Friction Heatmap" subtitle="Friction intensity by journey stage and issue type" className="fade-up">
          <div className="overflow-x-auto scroll-thin">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="label-xs py-2 px-3 text-left"></th>
                  {ISSUES.map((iss) => <th key={iss} className="label-xs py-2 px-3 text-center">{iss}</th>)}
                </tr>
              </thead>
              <tbody>
                {STAGES.map((st) => (
                  <tr key={st}>
                    <td className="py-2 px-3 text-[var(--text-2)] font-medium whitespace-nowrap">{st}</td>
                    {ISSUES.map((iss) => {
                      const v = cell(st, iss);
                      return (
                        <td key={iss} className="p-1.5" data-testid={`heat-${st}-${iss}`}>
                          <div className="rounded-md h-12 flex items-center justify-center font-mono text-sm font-bold text-white"
                            style={{ background: heatColor(v) }}>{v}</div>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center gap-4 mt-4 flex-wrap">
            {[["Low", "#10B981"], ["Moderate", "#3B82F6"], ["Elevated", "#FBBF24"], ["High", "#F97316"], ["Critical", "#EF4444"]].map(([l, c]) => (
              <div key={l} className="flex items-center gap-1.5 text-[11px] text-[var(--text-3)]"><span className="h-2.5 w-2.5 rounded" style={{ background: c }} />{l}</div>
            ))}
          </div>
        </Panel>
      )}

      {tab === "experience" && (
        <div className="grid lg:grid-cols-2 gap-4 md:gap-6 fade-up">
          <Panel testid="csat-trend" title="CSAT & Effort Trend" subtitle="Monthly satisfaction vs effort">
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={data.csat_trend} margin={{ left: -10, right: 10 }}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="month" stroke={CHART.axis} fontSize={11} tickLine={false} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} domain={[0, 5]} />
                <Tooltip {...tooltipStyle} />
                <Line type="monotone" dataKey="csat" stroke={CHART.green} strokeWidth={2.5} dot={false} name="CSAT" />
                <Line type="monotone" dataKey="effort" stroke={CHART.saffron} strokeWidth={2.5} dot={false} name="Effort" />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </LineChart>
            </ResponsiveContainer>
          </Panel>
          <Panel testid="languages" title="Language Demand" subtitle="Citizen interaction language share">
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie data={data.languages} dataKey="share" nameKey="lang" cx="50%" cy="50%" outerRadius={110} innerRadius={55} paddingAngle={3}>
                  {data.languages.map((d, i) => <Cell key={i} fill={CHART.series[i % 7]} />)}
                </Pie>
                <Tooltip {...tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </Panel>
          <Panel testid="call-drivers" className="lg:col-span-2" title="Grievance & Call-Driver Report" subtitle="Contact volume and avoidable share by driver">
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.call_drivers} margin={{ left: -10, right: 10 }}>
                <CartesianGrid stroke={CHART.grid} vertical={false} />
                <XAxis dataKey="driver" stroke={CHART.axis} fontSize={9} tickLine={false} angle={-20} textAnchor="end" height={70} />
                <YAxis stroke={CHART.axis} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="calls" fill={CHART.primary} radius={[5, 5, 0, 0]} name="Calls" />
                <Bar dataKey="avoidable" fill={CHART.saffron} radius={[5, 5, 0, 0]} name="Avoidable %" />
                <Legend wrapperStyle={{ fontSize: 12 }} />
              </BarChart>
            </ResponsiveContainer>
          </Panel>
        </div>
      )}

      {tab === "themes" && (
        <div className="grid lg:grid-cols-2 gap-4 fade-up">
          <Panel title="NLP grievance themes" subtitle="Voice-of-citizen text mining">
            <DataTable rowKey="theme" rows={griev?.themes || []} columns={[
              { key: "theme", label: "Theme" },
              { key: "count", label: "Count" },
              { key: "sentiment", label: "Sentiment" },
            ]} />
          </Panel>
          <Panel title="Experiments" subtitle="Service-flow A/B tests">
            <DataTable rowKey="id" rows={experiments?.experiments || []} columns={[
              { key: "name", label: "Experiment" },
              { key: "lift_pct", label: "Lift %" },
              { key: "status", label: "Status" },
            ]} />
          </Panel>
          <Panel title="Cohorts" subtitle="First-time vs repeat">
            <DataTable rowKey="segment" rows={data.cohorts || []} columns={[
              { key: "segment", label: "Segment" },
              { key: "completion", label: "Completion %" },
              { key: "csat", label: "CSAT" },
            ]} />
          </Panel>
          <Panel title="Complaint hotspots">
            <DataTable rowKey="district" rows={data.hotspots || []} columns={[
              { key: "district", label: "District" },
              { key: "complaints", label: "Complaints" },
            ]} />
          </Panel>
        </div>
      )}
    </div>
  );
}
